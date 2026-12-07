"""Retrieval-selection agent.

Its ONLY job: look at the user's prompt and choose the best retrieval method(s)
from the 4 available tools:
  1. semantic_search   - conceptual / how-does-X-work / architecture / docs questions
  2. bm25_search       - exact error messages, exact function/class/variable names
  3. dependency_lookup - callers, imports, affected/impacted components or modules
  4. log_search        - failures, exceptions, tracebacks, log analysis, failed tests
"""

import json
import re

from .gemini_client import ask_gemini

VALID_TOOLS = (
    "semantic_search",
    "bm25_search",
    "dependency_lookup",
    "log_search",
)

AGENT_SYSTEM_PROMPT = """You are a routing agent for a code assistant.
Your ONLY task is to choose the best 1 or 2 retrieval tools for the user's question.

Available tools:
- semantic_search: Find related code, docs, diagrams, or explain how a feature works.
- bm25_search: Find exact error messages, exact identifiers, function names, or keywords.
- dependency_lookup: Find affected components, callers, imports, or cross-file dependencies.
- log_search: Investigate failures, tracebacks, errors in logs, or failed test reports.

Reply with ONLY a JSON list of 1 or 2 tool names, for example:
["semantic_search"]
or
["log_search", "bm25_search"]
"""


def fallback_select_tools(prompt: str) -> list[str]:
    """Simple keyword fallback if Gemini is unavailable or returns invalid JSON."""
    text = prompt.lower()
    chosen = []

    if any(w in text for w in ("log", "traceback", "crash", "fail", "exception", "500", "401", "403", "timeout")):
        chosen.append("log_search")
    if any(w in text for w in ("depend", "impact", "affect", "caller", "calls", "import", "uses", "used by")):
        chosen.append("dependency_lookup")
    if any(w in text for w in ("error", "exact", "message", "string", "class ", "def ", "function ", "`")):
        chosen.append("bm25_search")

    if not chosen:
        chosen.append("semantic_search")

    return chosen[:2]


def select_retrieval_tools(prompt: str) -> list[str]:
    """Ask Gemini to pick the best retrieval tool(s) for this prompt."""
    try:
        raw = ask_gemini(f"User question: {prompt}", system_instruction=AGENT_SYSTEM_PROMPT)
        # Extract the JSON list even if the model wraps it in markdown fences
        match = re.search(r"\[.*?\]", raw, re.S)
        if match:
            parsed = json.loads(match.group(0))
            tools = [t for t in parsed if t in VALID_TOOLS]
            if tools:
                return list(dict.fromkeys(tools))[:2]
    except Exception:
        pass

    return fallback_select_tools(prompt)
