"use client";

import { useEffect, useState } from "react";
import {
  BarChart3,
  Target,
  FileCheck,
  Search,
  Clock,
  Play,
  ClipboardList,
  AlertTriangle,
  CheckCircle2,
  XCircle,
} from "lucide-react";
import { apiRequest } from "@/lib/api";

interface EvaluationProps {
  projectId: string;
  projectName: string;
}

interface EvalSummary {
  total_questions: number;
  completed_tests: number;
  passed_count: number;
  failed_count: number;
  answer_accuracy_pct: number;
  retrieval_accuracy_pct: number;
  citation_accuracy_pct: number;
  avg_response_time_s: number;
}

interface EvalCategory {
  name: string;
  questions: number;
  passed: number;
}

interface EvalTestResult {
  id: string;
  category: string;
  question: string;
  expected_answer: string;
  selected_tools: string[];
  retrieved_citations: string[];
  actual_answer: string;
  retrieval_hit: boolean;
  citation_hit: boolean;
  passed: boolean;
  status: "PASS" | "FAIL";
  evaluation_notes: string;
  response_time_s: number;
}

interface EvalPayload {
  available: boolean;
  repo_id?: string;
  timestamp_utc?: string;
  summary?: EvalSummary;
  categories?: EvalCategory[];
  limitations?: string[];
  results?: EvalTestResult[];
}

export default function EvaluationDashboard({
  projectId,
  projectName,
}: EvaluationProps) {
  const [data, setData] = useState<EvalPayload | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    apiRequest("/api/evaluation/results")
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {
        if (active) setData({ available: false });
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  async function handleRunEvaluation() {
    if (running) return;
    setRunning(true);
    setError("");
    try {
      const res = await apiRequest("/api/evaluation/run", {
        method: "POST",
        body: JSON.stringify({ repo_id: null }),
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run evaluation.");
    } finally {
      setRunning(false);
    }
  }

  const summary = data?.summary;
  const hasResults = Boolean(data?.available && summary);

  const metrics = [
    {
      title: "Answer Accuracy",
      value: hasResults ? `${summary!.answer_accuracy_pct}%` : "—",
      description: "Correctness & safety of generated answers",
      icon: Target,
      color: "text-blue-400",
    },
    {
      title: "Citation Accuracy",
      value: hasResults ? `${summary!.citation_accuracy_pct}%` : "—",
      description: "Expected file references cited",
      icon: FileCheck,
      color: "text-green-400",
    },
    {
      title: "Retrieval Accuracy",
      value: hasResults ? `${summary!.retrieval_accuracy_pct}%` : "—",
      description: "Relevant evidence retrieved in Top-6",
      icon: Search,
      color: "text-purple-400",
    },
    {
      title: "Response Time",
      value: hasResults ? `${summary!.avg_response_time_s}s` : "—",
      description: "Average answer generation time",
      icon: Clock,
      color: "text-amber-400",
    },
  ];

  const defaultCategories: EvalCategory[] = [
    { name: "Repository understanding", questions: 3, passed: 0 },
    { name: "Code understanding", questions: 4, passed: 0 },
    { name: "Document and image understanding", questions: 3, passed: 0 },
    { name: "Logs and SQL analysis", questions: 3, passed: 0 },
    { name: "Risk and impact analysis", questions: 3, passed: 0 },
  ];

  const categories = data?.categories?.length ? data.categories : defaultCategories;

  return (
    <section
      data-project-id={projectId}
      className="rounded-xl border border-slate-800 bg-slate-900 p-6"
    >
      {/* Evaluation heading */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <BarChart3 size={30} className="text-blue-400" />
          <div>
            <h2 className="text-xl font-bold">Evaluation Dashboard</h2>
            <p className="text-sm text-slate-400">
              Repository: {projectName}
              {data?.timestamp_utc ? ` · Last run: ${data.timestamp_utc}` : ""}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleRunEvaluation}
          disabled={running}
          className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-3 text-sm hover:bg-blue-500 disabled:opacity-50"
        >
          <Play size={17} />
          {running ? "Running Evaluation..." : "Run Evaluation"}
        </button>
      </div>

      {error && (
        <div className="mb-5 rounded-lg border border-red-800 bg-red-950/30 p-3 text-sm text-red-300">
          {error}
        </div>
      )}

      {/* Evaluation metrics */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map((metric) => {
          const Icon = metric.icon;
          return (
            <div
              key={metric.title}
              className="rounded-xl border border-slate-800 bg-slate-950 p-5"
            >
              <Icon size={25} className={metric.color} />
              <p className="mt-4 text-sm text-slate-400">{metric.title}</p>
              <p className="my-2 text-3xl font-bold">{metric.value}</p>
              <p className="text-xs text-slate-500">{metric.description}</p>
            </div>
          );
        })}
      </div>

      {/* Benchmark summary */}
      <div className="my-6 grid gap-4 sm:grid-cols-3">
        {[
          {
            label: "Planned Questions",
            value: hasResults ? summary!.total_questions : 16,
          },
          {
            label: "Completed Tests",
            value: hasResults ? `${summary!.passed_count}/${summary!.completed_tests} Passed` : 0,
          },
          {
            label: "Evaluation Progress",
            value: hasResults ? "100%" : "0%",
          },
        ].map((item) => (
          <div
            key={item.label}
            className="rounded-lg border border-slate-800 bg-slate-950 p-4"
          >
            <p className="text-sm text-slate-400">{item.label}</p>
            <p className="mt-2 text-2xl font-bold">{item.value}</p>
          </div>
        ))}
      </div>

      {/* Test categories */}
      <div className="overflow-hidden rounded-xl border border-slate-800">
        <div className="flex items-center gap-2 bg-slate-800 p-4">
          <ClipboardList size={20} />
          <h3 className="font-semibold">Benchmark Test Categories</h3>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-950 text-slate-400">
              <tr>
                <th className="p-4">Category</th>
                <th className="p-4">Questions</th>
                <th className="p-4">Status</th>
              </tr>
            </thead>
            <tbody>
              {categories.map((category) => (
                <tr key={category.name} className="border-t border-slate-800">
                  <td className="p-4">{category.name}</td>
                  <td className="p-4">{category.questions}</td>
                  <td className="p-4">
                    {hasResults ? (
                      <span className="text-emerald-400">
                        {category.passed}/{category.questions} Passed
                      </span>
                    ) : (
                      <span className="text-slate-400">Pending</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recorded per-question results */}
      {hasResults && data?.results && (
        <div className="mt-6 overflow-hidden rounded-xl border border-slate-800">
          <div className="bg-slate-800 p-4">
            <h3 className="font-semibold">
              Recorded Test Results ({data.results.length} Questions)
            </h3>
          </div>
          <div className="max-h-96 overflow-y-auto divide-y divide-slate-800 bg-slate-950">
            {data.results.map((item) => (
              <div key={item.id} className="p-4 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 font-medium text-slate-100">
                    {item.passed ? (
                      <CheckCircle2 size={16} className="text-emerald-400" />
                    ) : (
                      <XCircle size={16} className="text-red-400" />
                    )}
                    <span>
                      {item.id}: {item.question}
                    </span>
                  </div>
                  <span
                    className={`rounded px-2 py-0.5 text-xs font-semibold ${
                      item.passed
                        ? "bg-emerald-950 text-emerald-300"
                        : "bg-red-950 text-red-300"
                    }`}
                  >
                    {item.status} · {item.response_time_s}s
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-400">
                  Tools: {item.selected_tools.join(", ") || "none"} · Citations:{" "}
                  {item.retrieved_citations.slice(0, 3).join(", ") || "none"}
                </p>
                <p className="mt-2 whitespace-pre-wrap text-xs text-slate-300">
                  {item.actual_answer.slice(0, 280)}
                  {item.actual_answer.length > 280 ? "..." : ""}
                </p>
                <p className="mt-1 text-xs text-slate-500">{item.evaluation_notes}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Documented limitations */}
      {hasResults && data?.limitations && data.limitations.length > 0 && (
        <div className="mt-6 rounded-lg border border-amber-800 bg-amber-950/20 p-4 text-sm text-amber-300">
          <p className="mb-2 flex items-center gap-2 font-semibold">
            <AlertTriangle size={16} />
            Documented Limitations
          </p>
          <ul className="list-disc space-y-1 pl-5 text-xs text-amber-200/90">
            {data.limitations.map((lim, idx) => (
              <li key={idx}>{lim}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
