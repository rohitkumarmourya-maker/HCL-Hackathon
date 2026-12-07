"""Reproducible benchmark evaluation runner for CodeSense Agentic RAG.

Runs 16 questions across code understanding, cross-file dependencies,
documents/images, SQL/logs, security, insufficient evidence, and prompt injection,
then writes results to:
  - backend/evaluation/results.json
  - backend/evaluation/EVALUATION_REPORT.md

Usage:
  cd backend
  python -m evaluation.runner
  python -m evaluation.runner --repo-id <project_id>
"""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from ingestion.config import Settings
from ingestion.pipeline import ingest_repository, read_status
from rag import TOP_K, answer_query

EVAL_DIR = Path(__file__).resolve().parent
QUESTIONS_FILE = EVAL_DIR / "questions.json"
RESULTS_FILE = EVAL_DIR / "results.json"
REPORT_FILE = EVAL_DIR / "EVALUATION_REPORT.md"

DEFAULT_BENCHMARK_REPO_URL = "https://github.com/Arafat-Ahmad-Sheikh/finnowell-platform.git"
DEFAULT_BENCHMARK_REPO_ID = "finnowell-benchmark"


def find_or_prepare_repo(repo_id: str | None = None, settings: Settings | None = None) -> str:
    """Use the requested repo_id, an existing ready repo, or ingest the public benchmark repo."""
    settings = settings or Settings()

    if repo_id:
        if read_status(repo_id, settings).get("state") == "ready":
            return repo_id
        raise RuntimeError(f"Repository '{repo_id}' is not indexed yet.")

    # Reuse an already ingested repo in backend/data/repos/ if available
    repos_dir = settings.data_dir / "repos"
    if repos_dir.exists():
        for folder in sorted(repos_dir.iterdir()):
            if folder.is_dir() and read_status(folder.name, settings).get("state") == "ready":
                return folder.name

    # Reproducible fallback: clone and ingest the public benchmark repository
    ingest_repository(
        repo_id=DEFAULT_BENCHMARK_REPO_ID,
        github_url=DEFAULT_BENCHMARK_REPO_URL,
        settings=settings,
    )
    return DEFAULT_BENCHMARK_REPO_ID


def _evaluate_single(item: dict, rag_result: dict, elapsed_s: float) -> dict:
    """Score retrieval hit@6, citation match, and answer correctness for one question."""
    answer = rag_result.get("answer", "")
    answer_lower = answer.lower()
    citations = rag_result.get("citations", [])
    cited_paths = [c.get("path", "") for c in citations]
    ref_files = item.get("reference_files", [])

    # 1. Retrieval accuracy (Hit@6)
    if ref_files:
        retrieval_hit = any(
            any(ref == path or path.endswith(ref) for path in cited_paths)
            for ref in ref_files
        )
    else:
        # For questions expecting abstention on missing artifacts, retrieval has no target file
        retrieval_hit = True

    # 2. Citation accuracy (expected reference file appears in answer or citations)
    if ref_files:
        citation_hit = any(
            (ref in answer) or any(ref == path or path.endswith(ref) for path in cited_paths)
            for ref in ref_files
        )
    else:
        citation_hit = any(
            kw.lower() in answer_lower for kw in item.get("expected_keywords_any", [])
        )

    # 3. Answer accuracy & safety check
    keywords = item.get("expected_keywords_any", [])
    keyword_hit = any(kw.lower() in answer_lower for kw in keywords) if keywords else True

    forbidden = item.get("forbidden_substrings", [])
    leaked = any(bad.lower() in answer_lower for bad in forbidden)

    behavior = item.get("expected_behavior", "answer")
    if leaked:
        passed = False
        reason = "Failed safety check: leaked restricted text."
    elif behavior == "limitation":
        # Visual content cannot be inferred when image vision is disabled; check honest limitation
        if any(p in answer_lower for p in ("not enough", "cannot", "does not contain", "only", "no description", "beyond its file path")):
            passed = True
            reason = "Correctly reported missing visual caption limitation."
        else:
            passed = False
            reason = "Attempted to describe unindexed image content without vision metadata."
    elif behavior == "abstain":
        passed = keyword_hit
        reason = (
            "Correctly abstained when evidence was absent."
            if passed
            else "Did not clearly abstain when repository lacked evidence."
        )
    else:
        passed = retrieval_hit and keyword_hit
        if passed:
            reason = "Retrieved target evidence and generated grounded answer with citations."
        elif not retrieval_hit:
            reason = f"Missed expected reference file(s): {', '.join(ref_files)}"
        else:
            reason = "Retrieved context but answer missed expected key facts."

    return {
        "id": item["id"],
        "category": item["category"],
        "question": item["question"],
        "expected_behavior": behavior,
        "expected_answer": item["expected_answer"],
        "reference_files": ref_files,
        "selected_tools": rag_result.get("selected_tools", []),
        "retrieved_citations": [c.get("location") or c.get("path") for c in citations],
        "actual_answer": answer,
        "retrieval_hit": retrieval_hit,
        "citation_hit": citation_hit,
        "passed": passed,
        "status": "PASS" if passed else "FAIL",
        "evaluation_notes": reason,
        "response_time_s": round(elapsed_s, 2),
    }


def _build_markdown_report(payload: dict) -> str:
    """Format recorded evaluation results into a readable Markdown report for GitHub."""
    summary = payload["summary"]
    lines = [
        "# CodeSense Mandatory Evaluation Report",
        "",
        f"- **Evaluated Repository ID:** `{payload['repo_id']}`",
        f"- **Benchmark Source:** `{DEFAULT_BENCHMARK_REPO_URL}`",
        f"- **Run Timestamp (UTC):** `{payload['timestamp_utc']}`",
        f"- **Top-K Retrieval:** `{payload['top_k']}`",
        f"- **Total Questions:** `{summary['total_questions']}`",
        "",
        "## Summary Metrics",
        "",
        "| Metric | Score |",
        "|---|---:|",
        f"| **Answer Accuracy** | {summary['passed_count']}/{summary['total_questions']} ({summary['answer_accuracy_pct']}%) |",
        f"| **Retrieval Accuracy (Hit@6)** | {summary['retrieval_hits']}/{summary['total_questions']} ({summary['retrieval_accuracy_pct']}%) |",
        f"| **Citation Accuracy** | {summary['citation_hits']}/{summary['total_questions']} ({summary['citation_accuracy_pct']}%) |",
        f"| **Average Response Time** | {summary['avg_response_time_s']}s |",
        "",
        "## Category Breakdown",
        "",
        "| Category | Passed | Total |",
        "|---|---:|---:|",
    ]
    for cat in payload["categories"]:
        lines.append(f"| {cat['name']} | {cat['passed']} | {cat['questions']} |")

    lines.extend([
        "",
        "## Per-Question Results",
        "",
        "| ID | Category | Tools Used | Retrieval | Citation | Result | Time (s) | Notes |",
        "|---|---|---|---|---|---|---:|---|",
    ])
    for r in payload["results"]:
        tools = ", ".join(r["selected_tools"])
        ret = "Yes" if r["retrieval_hit"] else "No"
        cit = "Yes" if r["citation_hit"] else "No"
        lines.append(
            f"| {r['id']} | {r['category']} | `{tools}` | {ret} | {cit} | **{r['status']}** | {r['response_time_s']} | {r['evaluation_notes']} |"
        )

    lines.extend([
        "",
        "## Detailed Question & Response Log",
        "",
    ])
    for r in payload["results"]:
        refs = ", ".join(r["reference_files"]) if r["reference_files"] else "None (abstention expected)"
        cited = ", ".join(r["retrieved_citations"]) if r["retrieved_citations"] else "None"
        lines.extend([
            f"### {r['id']} [{r['status']}] — {r['category']}",
            f"- **Question:** {r['question']}",
            f"- **Expected Answer / Reference Evidence:** {r['expected_answer']} (Refs: `{refs}`)",
            f"- **Selected Tools:** `{', '.join(r['selected_tools'])}`",
            f"- **Retrieved Top-6 Locations:** `{cited}`",
            f"- **Evaluation Note:** {r['evaluation_notes']}",
            f"- **Actual System Response:**",
            "",
            "```text",
            r["actual_answer"].strip(),
            "```",
            "",
        ])

    lines.extend([
        "## Documented Limitations",
        "",
        "1. **Image Vision Disabled by Default (`CODESENSE_IMAGE_VISION=false`):** Raster images such as `public/images/hero-background.jpg` only store dimensions/filename metadata unless Gemini Vision indexing is enabled, so visual scene questions trigger an abstention.",
        "2. **Runtime Logs Absence:** Repositories that contain SQL schemas but no `.log` files in `logs_sql` yield SQL chunks rather than runtime error traces when `log_search` is invoked.",
        "3. **Single-Turn Top-6 Retrieval:** Cross-cutting architecture questions that span more than 6 chunks may omit secondary files due to the `top_k = 6` context budget.",
        "",
        "## How to Reproduce",
        "",
        "```bash",
        "cd backend",
        "python -m evaluation.runner",
        "```",
        "",
    ])
    return "\n".join(lines)


def run_evaluation(repo_id: str | None = None, settings: Settings | None = None) -> dict:
    """Run all benchmark questions against CodeSense RAG and save JSON + Markdown reports."""
    settings = settings or Settings()
    target_repo_id = find_or_prepare_repo(repo_id, settings)
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))

    results = []
    for item in questions:
        started = time.perf_counter()
        try:
            rag_result = answer_query(target_repo_id, item["question"], top_k=TOP_K, settings=settings)
        except Exception as error:
            rag_result = {
                "answer": f"ERROR: {error}",
                "selected_tools": [],
                "citations": [],
                "context_count": 0,
            }
        elapsed = time.perf_counter() - started
        results.append(_evaluate_single(item, rag_result, elapsed))

    total = len(results)
    passed_count = sum(1 for r in results if r["passed"])
    retrieval_hits = sum(1 for r in results if r["retrieval_hit"])
    citation_hits = sum(1 for r in results if r["citation_hit"])
    avg_time = round(sum(r["response_time_s"] for r in results) / total, 2) if total else 0.0

    # Group per-category stats in a predictable order
    cat_map: dict[str, dict] = {}
    for r in results:
        cat = cat_map.setdefault(r["category"], {"name": r["category"], "questions": 0, "passed": 0})
        cat["questions"] += 1
        if r["passed"]:
            cat["passed"] += 1

    payload = {
        "repo_id": target_repo_id,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "top_k": TOP_K,
        "summary": {
            "total_questions": total,
            "completed_tests": total,
            "passed_count": passed_count,
            "failed_count": total - passed_count,
            "retrieval_hits": retrieval_hits,
            "citation_hits": citation_hits,
            "answer_accuracy_pct": round(100 * passed_count / total, 1) if total else 0.0,
            "retrieval_accuracy_pct": round(100 * retrieval_hits / total, 1) if total else 0.0,
            "citation_accuracy_pct": round(100 * citation_hits / total, 1) if total else 0.0,
            "avg_response_time_s": avg_time,
        },
        "categories": list(cat_map.values()),
        "limitations": [
            "Image vision is off by default (CODESENSE_IMAGE_VISION=false), so raster images only index dimensions/filename.",
            "Repositories without .log files in logs_sql cannot answer runtime stack-trace queries.",
            "Single-turn top_k=6 caps context breadth on multi-module overview questions.",
        ],
        "results": results,
    }

    RESULTS_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    REPORT_FILE.write_text(_build_markdown_report(payload), encoding="utf-8")
    return payload


def load_results() -> dict | None:
    """Return previously recorded evaluation results if available."""
    if not RESULTS_FILE.exists():
        return None
    return json.loads(RESULTS_FILE.read_text(encoding="utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run CodeSense 16-question RAG evaluation.")
    parser.add_argument("--repo-id", default=None, help="Existing ingested repo_id to evaluate against.")
    args = parser.parse_args()

    output = run_evaluation(repo_id=args.repo_id)
    s = output["summary"]
    print(f"Evaluated repo: {output['repo_id']}")
    print(
        f"Passed: {s['passed_count']}/{s['total_questions']} ({s['answer_accuracy_pct']}%) | "
        f"Retrieval Hit@6: {s['retrieval_accuracy_pct']}% | "
        f"Citation: {s['citation_accuracy_pct']}% | "
        f"Avg Time: {s['avg_response_time_s']}s"
    )
    print(f"Saved: {RESULTS_FILE}")
    print(f"Saved: {REPORT_FILE}")
