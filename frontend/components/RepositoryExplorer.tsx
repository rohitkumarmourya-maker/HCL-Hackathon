"use client";

import { useEffect, useState, useRef } from "react";

import {
  FileCode,
  FileText,
  Image as ImageIcon,
  Database,
  Search,
  Loader2,
  FolderOpen,
  X,
  AlertCircle
} from "lucide-react";

import { apiRequest } from "@/lib/api";


type Category =
  | "code"
  | "documents"
  | "images"
  | "logs_sql_reports";


interface RepositoryFile {
  name: string;
  path: string;
  extension: string;
  size: number;
  category: Category;
}


interface RepositoryData {
  project_id: string;
  project_name: string;
  total_files: number;
  counts: Record<Category, number>;
  categories: Record<Category, RepositoryFile[]>;
}


interface FilePreview {
  type: "text" | "image" | "unsupported";
  name?: string;
  path?: string;
  content?: string;
  mime_type?: string;
  truncated?: boolean;
  message?: string;
}


interface RepositoryExplorerProps {
  projectId: string;
}


const categoryConfig = [
  {
    key: "code" as const,
    title: "Code files",
    description: "Source code and scripts",
    icon: FileCode,
    color: "text-blue-400"
  },
  {
    key: "documents" as const,
    title: "Documents & other",
    description: "PDF, Markdown and configuration",
    icon: FileText,
    color: "text-purple-400"
  },
  {
    key: "images" as const,
    title: "Images & diagrams",
    description: "Screenshots and architecture",
    icon: ImageIcon,
    color: "text-teal-400"
  },
  {
    key: "logs_sql_reports" as const,
    title: "Logs, SQL & reports",
    description: "Logs, schemas and test results",
    icon: Database,
    color: "text-amber-400"
  }
];


// Convert file size into readable format
function formatSize(bytes: number) {

  if (bytes < 1024) {
    return `${bytes} B`;
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}


export default function RepositoryExplorer({
  projectId
}: RepositoryExplorerProps) {

  const [data, setData] =
    useState<RepositoryData | null>(null);

  const [activeCategory, setActiveCategory] =
    useState<Category>("code");

  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");

  const [selectedFile, setSelectedFile] =
    useState<RepositoryFile | null>(null);

  const [preview, setPreview] =
    useState<FilePreview | null>(null);

  const [previewLoading, setPreviewLoading] =
    useState(false);

  const [previewError, setPreviewError] =
    useState("");

  const [visibleCount, setVisibleCount] =
    useState(100);


  // Scroll to the preview after the selected file is rendered
  const previewRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (selectedFile) {
      previewRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "start"
      });
    }
  }, [selectedFile]);

  // Load classified repository files
  useEffect(() => {

    let cancelled = false;

    apiRequest(`/api/projects/${projectId}/files`)

      .then((result: RepositoryData) => {

        if (!cancelled) {
          setData(result);
        }

      })

      .catch((err: unknown) => {

        if (!cancelled) {

          setError(
            err instanceof Error
              ? err.message
              : "Unable to load repository files"
          );

        }

      })

      .finally(() => {

        if (!cancelled) {
          setLoading(false);
        }

      });

    return () => {
      cancelled = true;
    };

  }, [projectId]);


  // Load preview of the selected file
  useEffect(() => {

    if (!selectedFile) {
      return;
    }

    let cancelled = false;

    const filePath = encodeURIComponent(
      selectedFile.path
    );

    apiRequest(
      `/api/projects/${projectId}/preview?path=${filePath}`
    )

      .then((result: FilePreview) => {

        if (!cancelled) {
          setPreview(result);
        }

      })

      .catch((err: unknown) => {

        if (!cancelled) {

          setPreviewError(
            err instanceof Error
              ? err.message
              : "Unable to preview file"
          );

        }

      })

      .finally(() => {

        if (!cancelled) {
          setPreviewLoading(false);
        }

      });

    return () => {
      cancelled = true;
    };

  }, [projectId, selectedFile]);


  // Open a file preview
  function handleFilePreview(file: RepositoryFile) {

    setPreview(null);

    setPreviewError("");

    setPreviewLoading(true);

    setSelectedFile({ ...file });
  }


  // Change the active category
  function handleCategoryChange(category: Category) {

    setActiveCategory(category);

    setSearch("");

    setVisibleCount(100);

    setSelectedFile(null);

    setPreview(null);
  }


  // Loading state
  if (loading) {

    return (

      <div className="flex items-center justify-center gap-3 py-12 text-slate-400">

        <Loader2
          size={20}
          className="animate-spin text-blue-400"
        />

        Classifying repository files...

      </div>

    );
  }


  // Error state
  if (error || !data) {

    return (

      <div className="mt-6 flex items-center gap-3 rounded-lg border border-red-800 bg-red-950/30 p-4 text-red-300">

        <AlertCircle size={20} />

        {error || "Repository files not available"}

      </div>

    );
  }


  // Search files within the selected category
  const filteredFiles = data.categories[
    activeCategory
  ].filter((file) =>

    file.path.toLowerCase().includes(
      search.toLowerCase()
    )

  );


  return (

    <section className="mt-8">

      {/* Explorer heading */}

      <div className="mb-6">

        <h3 className="text-xl font-semibold">
          Repository Explorer
        </h3>

        <p className="mt-2 text-sm text-slate-400">
          {data.total_files} files classified
          into four categories.
        </p>

      </div>


      {/* Four category cards */}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {categoryConfig.map((category) => {

          const Icon = category.icon;

          const isActive =
            activeCategory === category.key;

          return (

            <button
              key={category.key}
              type="button"
              aria-pressed={isActive}
              onClick={() =>
                handleCategoryChange(category.key)
              }
              className={`rounded-xl border p-5 text-left transition ${
                isActive
                  ? "border-blue-500 bg-blue-950/30"
                  : "border-slate-800 bg-slate-950 hover:border-slate-600"
              }`}
            >

              <Icon
                size={26}
                className={category.color}
              />

              <p className="mt-4 text-3xl font-bold">
                {data.counts[category.key]}
              </p>

              <h4 className="mt-2 text-sm font-semibold">
                {category.title}
              </h4>

              <p className="mt-1 text-xs text-slate-500">
                {category.description}
              </p>

            </button>

          );

        })}

      </div>


      {/* File list */}

      <div className="mt-6 overflow-hidden rounded-xl border border-slate-800 bg-slate-950">

        <div className="border-b border-slate-800 p-5">

          <div className="mb-4 flex items-center justify-between">

            <h4 className="font-semibold">

              {
                categoryConfig.find(
                  (category) =>
                    category.key === activeCategory
                )?.title
              }

            </h4>

            <span className="text-sm text-slate-400">
              {filteredFiles.length} files
            </span>

          </div>


          {/* File search */}

          <div className="relative">

            <Search
              size={18}
              className="absolute left-3 top-3 text-slate-500"
            />

            <input
              type="text"
              placeholder="Search files by name or path..."
              value={search}
              onChange={(event) => {

                setSearch(event.target.value);

                setVisibleCount(100);

              }}
              className="w-full rounded-lg border border-slate-700 bg-slate-900 py-3 pl-10 pr-4 text-sm outline-none focus:border-blue-500"
            />

          </div>

        </div>


        {/* File table */}

        {filteredFiles.length === 0 ? (

          <div className="p-10 text-center text-slate-500">

            <FolderOpen
              size={32}
              className="mx-auto mb-3"
            />

            No matching files found.

          </div>

        ) : (

          <div className="max-h-96 overflow-auto">

            <table className="w-full text-left text-sm">

              <thead className="sticky top-0 bg-slate-900 text-xs text-slate-400">

                <tr>

                  <th className="px-4 py-3">
                    File name / Path
                  </th>

                  <th className="px-4 py-3">
                    Size
                  </th>

                  <th className="px-4 py-3">
                    Action
                  </th>

                </tr>

              </thead>

              <tbody>

                {filteredFiles
                  .slice(0, visibleCount)
                  .map((file) => (

                    <tr
                      key={file.path}
                      className="border-t border-slate-800 hover:bg-slate-900"
                    >

                      <td className="px-4 py-3">

                        <div className="flex items-start gap-3">

                          <FileText
                            size={17}
                            className="mt-1 shrink-0 text-blue-400"
                          />

                          <div className="min-w-0">

                            <p className="break-all font-medium">
                              {file.name}
                            </p>

                            <p className="mt-1 break-all text-xs text-slate-500">
                              {file.path}
                            </p>

                          </div>

                        </div>

                      </td>

                      <td className="whitespace-nowrap px-4 py-3 text-slate-400">
                        {formatSize(file.size)}
                      </td>

                      <td className="px-4 py-3">

                        <button
                          type="button"
                          onClick={() =>
                            handleFilePreview(file)
                          }
                          className="rounded-md border border-slate-700 px-3 py-1.5 text-blue-400 hover:bg-slate-800"
                        >
                          View
                        </button>

                      </td>

                    </tr>

                  ))}

              </tbody>

            </table>

          </div>

        )}


        {/* Load more files */}

        {filteredFiles.length > visibleCount && (

          <div className="border-t border-slate-800 p-4 text-center">

            <button
              type="button"
              onClick={() =>
                setVisibleCount(
                  (previous) => previous + 100
                )
              }
              className="rounded-lg border border-slate-700 px-4 py-2 text-sm text-blue-400 hover:bg-slate-800"
            >
              Load more files
            </button>

          </div>

        )}

      </div>


      {/* Selected file preview */}

      {selectedFile && (

        <div
          ref={previewRef}
          className="mt-6 scroll-mt-6 overflow-hidden rounded-xl border border-slate-700 bg-slate-950"
        >

          <div className="flex items-center justify-between gap-4 border-b border-slate-800 bg-slate-900 p-4">

            <div className="min-w-0">

              <h4 className="break-all font-semibold">
                {selectedFile.name}
              </h4>

              <p className="mt-1 break-all text-xs text-slate-400">
                {selectedFile.path}
              </p>

            </div>

            <button
              type="button"
              aria-label="Close file preview"
              onClick={() => {

                setSelectedFile(null);

                setPreview(null);

              }}
              className="rounded-lg p-2 hover:bg-slate-800"
            >

              <X size={20} />

            </button>

          </div>


          {/* Preview loading */}

          {previewLoading && (

            <div className="flex items-center justify-center gap-3 p-10 text-slate-400">

              <Loader2
                size={20}
                className="animate-spin"
              />

              Loading file...

            </div>

          )}


          {/* Preview error */}

          {previewError && (

            <p className="p-5 text-sm text-red-400">
              {previewError}
            </p>

          )}


          {/* Text and code preview */}

          {!previewLoading &&
            preview?.type === "text" && (

              <div>

                {preview.truncated && (

                  <p className="border-b border-slate-800 p-3 text-xs text-amber-400">
                    Showing the first 200 KB of this file.
                  </p>

                )}

                <div className="max-h-[500px] overflow-auto p-4">

                  {(preview.content || "")
                    .split("\n")
                    .map((line, index) => (

                      <div
                        key={index}
                        className="flex min-w-max gap-4 font-mono text-xs leading-6"
                      >

                        <span className="w-10 shrink-0 select-none text-right text-slate-600">
                          {index + 1}
                        </span>

                        <pre className="whitespace-pre text-slate-300">
                          {line || " "}
                        </pre>

                      </div>

                    ))}

                </div>

              </div>

            )}


          {/* Image preview */}

          {!previewLoading &&
            preview?.type === "image" && (

              <div className="flex justify-center p-6">

                {/* Local authenticated image preview */}
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={`data:${preview.mime_type};base64,${preview.content}`}
                  alt={selectedFile.name}
                  className="max-h-[500px] max-w-full rounded-lg object-contain"
                />

              </div>

            )}


          {/* Unsupported preview */}

          {!previewLoading &&
            preview?.type === "unsupported" && (

              <div className="p-10 text-center text-slate-400">

                <FileText
                  size={32}
                  className="mx-auto mb-4"
                />

                <p className="text-sm">
                  {preview.message}
                </p>

              </div>

            )}

        </div>

      )}

    </section>

  );
}
