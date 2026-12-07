
"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { apiRequest } from "@/lib/api";

interface AuthFormProps {
  mode: "login" | "register";
}

export default function AuthForm({ mode }: AuthFormProps) {
  const router = useRouter();

  const isRegister = mode === "register";

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();

    setLoading(true);
    setError("");

    try {
      if (isRegister) {
        // Register a new user
        await apiRequest("/api/auth/register", {
          method: "POST",
          body: JSON.stringify({
            name,
            email,
            password,
          }),
        });

        router.push("/login");
      } else {
        // Authenticate the existing user
        const data = await apiRequest("/api/auth/login", {
          method: "POST",
          body: JSON.stringify({
            email,
            password,
          }),
        });

        // Store the JWT token
        sessionStorage.setItem(
          "access_token",
          data.access_token
        );

        router.replace("/dashboard");
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong"
      );
    } finally {
      setLoading(false);
    }
  }

  const inputStyle =
    "w-full rounded-lg border border-slate-700 " +
    "bg-slate-950 px-4 py-3 text-white outline-none " +
    "placeholder:text-slate-500 focus:border-blue-500";

  return (
    <main className="min-h-screen bg-[#0b1120] text-white">

      {/* Header */}

      <header className="mx-auto max-w-7xl px-8 py-6">
        <Link href="/" className="flex items-center gap-3">

          <span className="rounded-lg bg-blue-600 px-3 py-2 font-mono">
            {"</>"}
          </span>

          <span className="text-xl font-bold">
            CodeSense
          </span>

        </Link>
      </header>

      <div className="mx-auto grid min-h-[80vh] max-w-6xl items-center gap-12 px-8 py-12 md:grid-cols-2">

        {/* Left section */}

        <section className="hidden md:block">

          <p className="mb-4 text-sm font-semibold tracking-widest text-blue-400">
            AI SOFTWARE ENGINEERING ASSISTANT
          </p>

          <h1 className="mb-6 text-5xl font-bold leading-tight">
            Understand your
            <span className="block text-blue-400">
              codebase.
            </span>
          </h1>

          <p className="mb-8 max-w-md text-lg leading-relaxed text-slate-400">
            Explore repositories, investigate issues and
            understand software architecture using
            Multimodal Agentic RAG.
          </p>

          <div className="space-y-4 text-slate-300">

            {[
              "Intelligent repository exploration",
              "Multimodal code and diagram analysis",
              "Evidence-backed engineering answers",
            ].map((feature) => (
              <div key={feature} className="flex items-center gap-3">
                <span className="text-blue-400">✓</span>
                {feature}
              </div>
            ))}

          </div>

        </section>

        {/* Login and registration form */}

        <section className="w-full max-w-md justify-self-center rounded-2xl border border-slate-800 bg-slate-900 p-8 shadow-2xl">

          <h2 className="mb-2 text-3xl font-bold">
            {isRegister ? "Create account" : "Welcome back"}
          </h2>

          <p className="mb-8 text-sm text-slate-400">
            {isRegister
              ? "Create your CodeSense workspace."
              : "Sign in to your engineering workspace."}
          </p>

          {error && (
            <div
              role="alert"
              className="mb-5 rounded-lg border border-red-800 bg-red-950/50 p-3 text-sm text-red-300"
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">

            {isRegister && (
              <div>

                <label htmlFor="name" className="mb-2 block text-sm">
                  Full name
                </label>

                <input
                  id="name"
                  type="text"
                  placeholder="Enter your name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className={inputStyle}
                  autoComplete="name"
                  minLength={2}
                  maxLength={100}
                  required
                />

              </div>
            )}

            <div>

              <label htmlFor="email" className="mb-2 block text-sm">
                Email address
              </label>

              <input
                id="email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className={inputStyle}
                autoComplete="email"
                required
              />

            </div>

            <div>

              <label htmlFor="password" className="mb-2 block text-sm">
                Password
              </label>

              <div className="relative">

                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className={`${inputStyle} pr-16`}
                  autoComplete={
                    isRegister ? "new-password" : "current-password"
                  }
                  minLength={isRegister ? 8 : 1}
                  maxLength={128}
                  required
                />

                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-3.5 text-xs text-slate-400 hover:text-white"
                >
                  {showPassword ? "Hide" : "Show"}
                </button>

              </div>

              {isRegister && (
                <p className="mt-2 text-xs text-slate-500">
                  Password must contain at least 8 characters.
                </p>
              )}

            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-blue-600 py-3 font-semibold transition hover:bg-blue-500 disabled:opacity-50"
            >
              {loading
                ? "Please wait..."
                : isRegister
                  ? "Create account"
                  : "Sign in"}
            </button>

          </form>

          <p className="mt-6 text-center text-sm text-slate-400">

            {isRegister
              ? "Already have an account?"
              : "Don't have an account?"}

            <Link
              href={isRegister ? "/login" : "/register"}
              className="ml-2 font-medium text-blue-400 hover:text-blue-300"
            >
              {isRegister ? "Sign in" : "Sign up"}
            </Link>

          </p>

        </section>

      </div>

      <footer className="pb-6 text-center text-xs text-slate-500">
        CodeSense · AI Software Engineering Assistant
      </footer>

    </main>
  );
}
