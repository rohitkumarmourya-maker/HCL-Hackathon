"use client";

import {
  useEffect,
  useState,
  useRef,
  type SyntheticEvent
} from "react";
import AIChatbot from "@/components/AIChatbot";
import EvaluationDashboard from "@/components/EvaluationDashboard";
import { useRouter } from "next/navigation";
import RepositoryExplorer from "@/components/RepositoryExplorer";
import {
  Code2,
  GitBranch,
  UploadCloud,
  FolderGit2,
  FileArchive,
  LogOut,
  Loader2,
  CheckCircle2,
  AlertCircle,
  Files,
  FolderOpen,
  Plus
} from "lucide-react";

import { apiRequest } from "@/lib/api";


interface User {
  id: number;
  name: string;
  email: string;
}


interface Project {
  id: string;
  name: string;
  source_type: "github" | "zip";
  source_url: string | null;
  status: string;
  total_files: number;
  created_at: string;
}


export default function DashboardPage() {

  const router = useRouter();

  const [user, setUser] = useState<User | null>(null);

  const [projects, setProjects] = useState<Project[]>([]);

  const [githubUrl, setGithubUrl] = useState("");

  const [zipFile, setZipFile] = useState<File | null>(null);

  const [loading, setLoading] = useState<
    "github" | "zip" | null
  >(null);

  const [error, setError] = useState("");

  const [success, setSuccess] = useState("");

  const [selectedProject, setSelectedProject] =
    useState<Project | null>(null);
const [activeTab, setActiveTab] = useState<
  "files" | "chat" | "evaluation"
>("files");
const projectDetailsRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
    if (selectedProject) {
        projectDetailsRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "start"
        });
    }
    }, [selectedProject]);
    useEffect(() => {
        setActiveTab("files");
        }, [selectedProject?.id]);


  // Verify user and load previous projects
  useEffect(() => {

    const token = sessionStorage.getItem("access_token");

    if (!token) {

      router.replace("/login");

      return;
    }

    apiRequest("/api/auth/me")

      .then((data) => {

        setUser(data);

        return apiRequest("/api/projects");

      })

      .then((data) => setProjects(data))

      .catch((err) => {

        setError(err instanceof Error ? err.message : "Unable to load workspace");

      });

  }, [router]);


  // Import a GitHub repository
  async function handleGithubImport(
    e: SyntheticEvent<HTMLFormElement>
  ) {

    e.preventDefault();

    setError("");
    setSuccess("");
    setLoading("github");

    try {

      const project = await apiRequest(
        "/api/projects/github",
        {
          method: "POST",
          body: JSON.stringify({
            url: githubUrl
          })
        }
      );

      setProjects((previous) => [
        project,
        ...previous
      ]);

      setGithubUrl("");

      setSuccess(
        `${project.name} imported successfully.`
      );

      setSelectedProject(project);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "GitHub import failed"
      );

    } finally {

      setLoading(null);

    }
  }


  // Upload and extract a ZIP file
  async function handleZipUpload(
    e: SyntheticEvent<HTMLFormElement>
  ) {

    e.preventDefault();

    setError("");
    setSuccess("");

    if (!zipFile) {

      setError("Please select a ZIP file");

      return;
    }

    if (!zipFile.name.toLowerCase().endsWith(".zip")) {

      setError("Only ZIP files are supported");

      return;
    }

    if (zipFile.size > 50 * 1024 * 1024) {

      setError("ZIP file must be smaller than 50 MB");

      return;
    }

    setLoading("zip");

    try {

      const formData = new FormData();

      formData.append("file", zipFile);

      const project = await apiRequest(
        "/api/projects/upload",
        {
          method: "POST",
          body: formData
        }
      );

      setProjects((previous) => [
        project,
        ...previous
      ]);

      setZipFile(null);

      setSuccess(
        `${project.name} extracted successfully.`
      );

      setSelectedProject(project);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "ZIP upload failed"
      );

    } finally {

      setLoading(null);

    }
  }


  // Logout the current user
  function handleLogout() {

    sessionStorage.removeItem("access_token");

    router.replace("/login");
  }


  if (!user) {

    return (

      <main className="flex min-h-screen flex-col items-center justify-center gap-4 bg-[#0b1120] text-white">

        {error ? (

          <>
            <p className="text-red-400">{error}</p>

            <button
              onClick={handleLogout}
              className="rounded-lg bg-blue-600 px-4 py-2"
            >
              Back to login
            </button>
          </>

        ) : (

          <>
            <Loader2 className="animate-spin text-blue-400" />

            <p>Verifying your session...</p>
          </>

        )}

      </main>

    );
  }


  return (

    <main className="min-h-screen bg-[#0b1120] text-white">

      {/* Navigation bar */}

      <nav className="flex items-center justify-between border-b border-slate-800 px-8 py-5">

        <div className="flex items-center gap-3">

          <div className="rounded-lg bg-blue-600 p-2">

            <Code2 size={24} />

          </div>

          <div>

            <h1 className="text-xl font-bold">
              CodeSense
            </h1>

            <p className="text-xs text-slate-500">
              AI Engineering Workspace
            </p>

          </div>

        </div>

        <div className="flex items-center gap-4">

          <span className="hidden text-sm text-slate-400 sm:block">
            {user.name}
          </span>

          <button
            onClick={handleLogout}
            className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm hover:bg-slate-800"
          >

            <LogOut size={16} />

            Logout

          </button>

        </div>

      </nav>


      <section className="mx-auto max-w-6xl px-6 py-10">

        {/* Dashboard heading */}

        <div className="mb-8">

          <p className="mb-2 text-sm text-blue-400">
            YOUR WORKSPACE
          </p>

          <h2 className="mb-2 text-3xl font-bold">
            Repository Dashboard
          </h2>

          <p className="text-slate-400">
            Welcome, {user.name}. Import a repository
            to explore your codebase.
          </p>

        </div>


        {/* Summary cards */}

        <div className="mb-8 grid gap-4 sm:grid-cols-3">

          <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">

            <FolderGit2 className="mb-3 text-blue-400" />

            <p className="text-sm text-slate-400">
              Total repositories
            </p>

            <p className="mt-2 text-3xl font-bold">
              {projects.length}
            </p>

          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">

            <Files className="mb-3 text-purple-400" />

            <p className="text-sm text-slate-400">
              Extracted files
            </p>

            <p className="mt-2 text-3xl font-bold">

              {projects.reduce(
                (total, project) =>
                  total + project.total_files,
                0
              )}

            </p>

          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">

            <CheckCircle2 className="mb-3 text-green-400" />

            <p className="text-sm text-slate-400">
              Extracted repositories
            </p>

            <p className="mt-2 text-3xl font-bold">

              {projects.filter(
                (project) =>
                  project.status === "extracted"
              ).length}

            </p>

          </div>

        </div>


        {/* Error and success messages */}

        {error && (

          <div
            role="alert"
            className="mb-6 flex items-center gap-3 rounded-lg border border-red-800 bg-red-950/40 p-4 text-red-300"
          >

            <AlertCircle size={20} />

            {error}

          </div>

        )}

        {success && (

          <div
            role="status"
            className="mb-6 flex items-center gap-3 rounded-lg border border-green-800 bg-green-950/40 p-4 text-green-300"
          >

            <CheckCircle2 size={20} />

            {success}

          </div>

        )}


        {/* Import repository section */}

        <h3 className="mb-4 flex items-center gap-2 text-xl font-semibold">

          <Plus size={20} />

          Add a repository

        </h3>


        <div className="grid gap-6 md:grid-cols-2">

          {/* GitHub import card */}

          <form
            onSubmit={handleGithubImport}
            className="flex flex-col rounded-xl border border-slate-800 bg-slate-900 p-6"
          >

            <GitBranch size={32} className="mb-4" />

            <h4 className="mb-2 text-xl font-semibold">
              Import from GitHub
            </h4>

            <p className="mb-6 text-sm text-slate-400">
              Clone a public GitHub repository
              directly into your workspace.
            </p>

            <label
              htmlFor="github-url"
              className="mb-2 text-sm"
            >
              Repository URL
            </label>

            <input
              id="github-url"
              type="url"
              placeholder="https://github.com/user/repository"
              value={githubUrl}
              onChange={(e) =>
                setGithubUrl(e.target.value)
              }
              required
              disabled={loading !== null}
              className="mb-4 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-sm outline-none focus:border-blue-500"
            />

            <button
              type="submit"
              disabled={loading !== null}
              className="mt-auto flex items-center justify-center gap-2 rounded-lg bg-blue-600 py-3 font-medium hover:bg-blue-500 disabled:opacity-50"
            >

              {loading === "github" ? (

                <>
                  <Loader2
                    size={18}
                    className="animate-spin"
                  />

                  Importing repository...
                </>

              ) : (

                <>
                  <GitBranch size={18} />

                  Import repository
                </>

              )}

            </button>

          </form>


          {/* ZIP upload card */}

          <form
            onSubmit={handleZipUpload}
            className="flex flex-col rounded-xl border border-slate-800 bg-slate-900 p-6"
          >

            <FileArchive
              size={32}
              className="mb-4 text-blue-400"
            />

            <h4 className="mb-2 text-xl font-semibold">
              Upload ZIP file
            </h4>

            <p className="mb-6 text-sm text-slate-400">
              Upload a compressed project from
              your local system.
            </p>

            <label className="mb-4 flex cursor-pointer flex-col items-center rounded-lg border border-dashed border-slate-600 bg-slate-950 p-5 hover:border-blue-500">

              <UploadCloud
                size={28}
                className="mb-2 text-blue-400"
              />

              <span className="max-w-full break-all text-sm">

                {zipFile
                  ? zipFile.name
                  : "Click to select ZIP file"}

              </span>

              <span className="mt-1 text-xs text-slate-500">
                Maximum file size: 50 MB
              </span>

              <input
                type="file"
                accept=".zip"
                disabled={loading !== null}
                className="hidden"
                onChange={(e) =>
                  setZipFile(
                    e.target.files?.[0] || null
                  )
                }
              />

            </label>

            <button
              type="submit"
              disabled={!zipFile || loading !== null}
              className="mt-auto flex items-center justify-center gap-2 rounded-lg bg-blue-600 py-3 font-medium hover:bg-blue-500 disabled:opacity-50"
            >

              {loading === "zip" ? (

                <>
                  <Loader2
                    size={18}
                    className="animate-spin"
                  />

                  Extracting repository...
                </>

              ) : (

                <>
                  <UploadCloud size={18} />

                  Upload project
                </>

              )}

            </button>

          </form>

        </div>


        {/* Import status */}

        {loading && (

          <div className="mt-6 rounded-xl border border-blue-900 bg-blue-950/30 p-5">

            <div className="flex items-center gap-3">

              <Loader2
                className="animate-spin text-blue-400"
              />

              <div>

                <p className="font-medium">
                  Processing your repository
                </p>

                <p className="mt-1 text-sm text-slate-400">
                  Downloading or extracting files
                  and removing unnecessary folders.
                </p>

              </div>

            </div>

            <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-800">

              <div className="h-full w-1/2 animate-pulse rounded-full bg-blue-500" />

            </div>

          </div>

        )}


        {/* Imported repositories */}

        <div className="mt-12">

          <h3 className="mb-5 text-xl font-semibold">
            Your repositories
          </h3>

          {projects.length === 0 ? (

            <div className="rounded-xl border border-dashed border-slate-700 p-12 text-center">

              <FolderOpen
                size={40}
                className="mx-auto mb-4 text-slate-500"
              />

              <h4 className="font-medium">
                No repositories yet
              </h4>

              <p className="mt-2 text-sm text-slate-500">
                Import a GitHub repository or upload
                a ZIP file to get started.
              </p>

            </div>

          ) : (

            <div className="grid gap-4 md:grid-cols-2">

              {projects.map((project) => (

                <div
                  key={project.id}
                  className="rounded-xl border border-slate-800 bg-slate-900 p-5"
                >

                  <div className="flex items-start gap-3">

                    <div className="rounded-lg bg-blue-950 p-3">

                      <FolderGit2
                        className="text-blue-400"
                      />

                    </div>

                    <div className="min-w-0 flex-1">

                      <h4 className="break-all font-semibold">
                        {project.name}
                      </h4>

                      <p className="mt-1 text-xs text-slate-400">

                        {project.source_type === "github"
                          ? "GitHub repository"
                          : "ZIP upload"}

                      </p>

                    </div>

                    <span className="rounded-full bg-green-950 px-3 py-1 text-xs text-green-400">
                      Extracted
                    </span>

                  </div>

                  <div className="my-4 border-t border-slate-800" />

                  <div className="flex items-center justify-between">

                    <span className="text-sm text-slate-400">
                      {project.total_files} files
                    </span>

                    <button
                      onClick={() =>
                        setSelectedProject(project)
                      }
                      className="flex items-center gap-2 text-sm text-blue-400 hover:text-blue-300"
                    >

                      <FolderOpen size={16} />

                      View project

                    </button>

                  </div>

                </div>

              ))}

            </div>

          )}

        </div>


        {/* Selected repository details */}

        {selectedProject && (

          <div
                ref={projectDetailsRef}
                className="mt-10 scroll-mt-6 rounded-xl border border-slate-700 bg-slate-900 p-6"
            >

            <div className="mb-5 flex items-center justify-between">

              <h3 className="break-all text-xl font-semibold">
                {selectedProject.name}
              </h3>

              <button
                onClick={() =>
                  setSelectedProject(null)
                }
                className="text-sm text-slate-400 hover:text-white"
              >
                Close
              </button>

            </div>

            <div className="grid gap-4 sm:grid-cols-3">

              <div>

                <p className="text-xs text-slate-400">
                  Source
                </p>

                <p className="mt-2 font-medium">
                  {selectedProject.source_type}
                </p>

              </div>

              <div>

                <p className="text-xs text-slate-400">
                  Total files
                </p>

                <p className="mt-2 font-medium">
                  {selectedProject.total_files}
                </p>

              </div>

              <div>

                <p className="text-xs text-slate-400">
                  Status
                </p>

                <p className="mt-2 text-green-400">
                  Extraction complete
                </p>

              </div>

            </div>

            
{/* Repository navigation tabs */}

        <div className="mt-8 flex flex-wrap gap-3 border-b border-slate-800 pb-4">

        {([
            { key: "files", label: "Repository Explorer" },
            { key: "chat", label: "AI Assistant" },
            { key: "evaluation", label: "Evaluation" }
        ] as const).map(tab => (

            <button
            key={tab.key}
            type="button"
            onClick={() => setActiveTab(tab.key)}
            className={`rounded-lg px-5 py-3 text-sm font-medium transition ${
                activeTab === tab.key
                ? "bg-blue-600 text-white"
                : "bg-slate-800 text-slate-400 hover:text-white"
            }`}
            >
            {tab.label}
            </button>

        ))}

        </div>

        {/* Repository explorer tab */}

        <div className={activeTab === "files" ? "block" : "hidden"}>

        <RepositoryExplorer
            key={selectedProject.id}
            projectId={selectedProject.id}
        />

        </div>

        {/* AI assistant tab */}

        <div className={activeTab === "chat" ? "mt-6 block" : "hidden"}>

        <AIChatbot
            key={selectedProject.id}
            projectId={selectedProject.id}
            projectName={selectedProject.name}
        />

        </div>

        {/* Evaluation tab */}

        <div className={activeTab === "evaluation" ? "mt-6 block" : "hidden"}>

        <EvaluationDashboard
            key={selectedProject.id}
            projectId={selectedProject.id}
            projectName={selectedProject.name}
        />

        </div>


          </div>

        )}

      </section>

    </main>

  );
}
