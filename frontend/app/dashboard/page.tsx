
"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiRequest } from "@/lib/api";

interface User {
  id: number;
  name: string;
  email: string;
}

export default function DashboardPage() {
  const router = useRouter();

  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    const token = sessionStorage.getItem("access_token");

    // Redirect if the user is not logged in
    if (!token) {
      router.replace("/login");
      return;
    }

    // Verify the JWT with the backend
    apiRequest("/api/auth/me")
      .then((data) => setUser(data))
      .catch(() => {
        sessionStorage.removeItem("access_token");
        router.replace("/login");
      });
  }, [router]);

  function handleLogout() {
    sessionStorage.removeItem("access_token");
    router.replace("/login");
  }

  if (!user) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#0b1120] text-white">
        Verifying your session...
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#0b1120] text-white">

      {/* Navigation bar */}

      <nav className="flex items-center justify-between border-b border-slate-800 px-8 py-5">

        <div className="flex items-center gap-3">

          <span className="rounded-lg bg-blue-600 px-3 py-2 font-mono">
            {"</>"}
          </span>

          <h1 className="text-xl font-bold">
            CodeSense
          </h1>

        </div>

        <div className="flex items-center gap-4">

          <span className="text-sm text-slate-400">
            {user.name}
          </span>

          <button
            onClick={handleLogout}
            className="rounded-lg border border-slate-700 px-4 py-2 text-sm hover:bg-slate-800"
          >
            Logout
          </button>

        </div>

      </nav>

      {/* Dashboard content */}

      <section className="mx-auto max-w-6xl px-8 py-12">

        <h2 className="mb-3 text-3xl font-bold">
          Welcome, {user.name}
        </h2>

        <p className="text-slate-400">
          Your AI-powered software engineering workspace.
        </p>

        <div className="mt-10 rounded-xl border border-dashed border-slate-700 bg-slate-900 p-12 text-center">

          <h3 className="mb-3 text-xl font-semibold">
            Add your first repository
          </h3>

          <p className="text-slate-400">
            Import a GitHub repository or upload a ZIP
            file to start exploring your codebase.
          </p>

        </div>

      </section>

    </main>
  );
}
