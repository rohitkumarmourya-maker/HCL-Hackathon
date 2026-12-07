
"use client";

import {
  BarChart3,
  Target,
  FileCheck,
  Search,
  Clock,
  Play,
  ClipboardList
} from "lucide-react";

interface EvaluationProps {
  projectId: string;
  projectName: string;
}

export default function EvaluationDashboard({
  projectId,
  projectName
}: EvaluationProps) {

  const metrics = [
    {
      title: "Answer Accuracy",
      description: "Correctness of generated answers",
      icon: Target,
      color: "text-blue-400"
    },
    {
      title: "Citation Accuracy",
      description: "Correct file and line references",
      icon: FileCheck,
      color: "text-green-400"
    },
    {
      title: "Retrieval Accuracy",
      description: "Relevant files retrieved",
      icon: Search,
      color: "text-purple-400"
    },
    {
      title: "Response Time",
      description: "Average answer generation time",
      icon: Clock,
      color: "text-amber-400"
    }
  ];

  const testCategories = [
    {
      name: "Repository understanding",
      questions: 3
    },
    {
      name: "Code understanding",
      questions: 4
    },
    {
      name: "Document and image understanding",
      questions: 3
    },
    {
      name: "Logs and SQL analysis",
      questions: 3
    },
    {
      name: "Risk and impact analysis",
      questions: 2
    }
  ];

  return (
    <section
      data-project-id={projectId}
      className="rounded-xl border border-slate-800 bg-slate-900 p-6"
    >

      {/* Evaluation heading */}

      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">

        <div className="flex items-center gap-3">

          <BarChart3
            size={30}
            className="text-blue-400"
          />

          <div>
            <h2 className="text-xl font-bold">
              Evaluation Dashboard
            </h2>

            <p className="text-sm text-slate-400">
              Repository: {projectName}
            </p>
          </div>

        </div>

        <button
          type="button"
          disabled
          title="Evaluation backend integration pending"
          className="flex cursor-not-allowed items-center gap-2 rounded-lg bg-blue-600 px-4 py-3 text-sm opacity-50"
        >
          <Play size={17} />
          Run Evaluation
        </button>

      </div>

      {/* Evaluation metrics */}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {metrics.map(metric => {

          const Icon = metric.icon;

          return (

            <div
              key={metric.title}
              className="rounded-xl border border-slate-800 bg-slate-950 p-5"
            >

              <Icon
                size={25}
                className={metric.color}
              />

              <p className="mt-4 text-sm text-slate-400">
                {metric.title}
              </p>

              <p className="my-2 text-3xl font-bold">
                —
              </p>

              <p className="text-xs text-slate-500">
                {metric.description}
              </p>

            </div>

          );

        })}

      </div>

      {/* Benchmark summary */}

      <div className="my-6 grid gap-4 sm:grid-cols-3">

        {[
          { label: "Planned Questions", value: 15 },
          { label: "Completed Tests", value: 0 },
          { label: "Evaluation Progress", value: "0%" }
        ].map(item => (

          <div
            key={item.label}
            className="rounded-lg border border-slate-800 bg-slate-950 p-4"
          >
            <p className="text-sm text-slate-400">
              {item.label}
            </p>

            <p className="mt-2 text-2xl font-bold">
              {item.value}
            </p>
          </div>

        ))}

      </div>

      {/* Test categories */}

      <div className="overflow-hidden rounded-xl border border-slate-800">

        <div className="flex items-center gap-2 bg-slate-800 p-4">

          <ClipboardList size={20} />

          <h3 className="font-semibold">
            Benchmark Test Categories
          </h3>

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

              {testCategories.map(category => (

                <tr
                  key={category.name}
                  className="border-t border-slate-800"
                >

                  <td className="p-4">
                    {category.name}
                  </td>

                  <td className="p-4">
                    {category.questions}
                  </td>

                  <td className="p-4 text-slate-400">
                    Pending
                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      </div>

      <div className="mt-6 rounded-lg border border-amber-800 bg-amber-950/20 p-4 text-sm text-amber-400">
        Evaluation results will be displayed once
        the testing backend is connected.
      </div>

    </section>
  );
}
