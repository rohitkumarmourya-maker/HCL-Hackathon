
"use client";

import { useState } from "react";
import { apiRequest } from "@/lib/api";
import { Bot, Send, User, MessageSquare } from "lucide-react";

interface Message {
  role: "user" | "assistant";
  content: string;
}

interface ChatbotProps {
  projectId: string;
  projectName: string;
}

export default function AIChatbot({
  projectId,
  projectName
}: ChatbotProps) {

  const [question, setQuestion] = useState("");

  const [loading, setLoading] = useState(false);

  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content: `Welcome! Ask questions about ${projectName}.`
    }
  ]);

  const suggestions = [
    "Explain the repository architecture",
    "How does authentication work?",
    "Which files handle database operations?",
    "What are the possible bugs and risks?"
  ];

  // Submit a question to the RAG backend (POST /api/chat)
  async function sendMessage(text: string) {

    const prompt = text.trim();

    if (!prompt || loading) return;

    setMessages(previous => [...previous, { role: "user", content: prompt }]);
    setQuestion("");
    setLoading(true);

    let reply: string;

    try {

      const data = await apiRequest("/api/chat", {
        method: "POST",
        body: JSON.stringify({ repo_id: projectId, prompt })
      });

      const sources = (data.citations ?? [])
        .map((c: { location: string }) => `- ${c.location}`)
        .join("\n");

      reply = sources ? `${data.answer}\n\nRetrieved evidence:\n${sources}` : data.answer;

    } catch (error) {

      reply = error instanceof Error ? error.message : "Something went wrong. Please try again.";

    }

    setMessages(previous => [...previous, { role: "assistant", content: reply }]);
    setLoading(false);
  }

  return (
    <section
      data-project-id={projectId}
      className="rounded-xl border border-slate-800 bg-slate-900 p-6"
    >

      {/* Chatbot heading */}

      <div className="mb-5 flex items-center gap-3">

        <div className="rounded-lg bg-blue-950 p-3">
          <Bot className="text-blue-400" size={26} />
        </div>

        <div>
          <h2 className="text-xl font-bold">
            AI Repository Assistant
          </h2>

          <p className="text-sm text-slate-400">
            Repository: {projectName}
          </p>
        </div>

      </div>

      {/* Chat messages */}

      <div className="h-96 space-y-4 overflow-y-auto rounded-xl bg-slate-950 p-5">

        {messages.map((message, index) => (

          <div
            key={index}
            className={`flex gap-3 ${
              message.role === "user"
                ? "flex-row-reverse"
                : ""
            }`}
          >

            <div className="h-fit rounded-lg bg-slate-800 p-2">

              {message.role === "assistant"
                ? <Bot size={18} />
                : <User size={18} />
              }

            </div>

            <div
              className={`max-w-[80%] whitespace-pre-wrap break-words rounded-xl p-4 text-sm ${
                message.role === "user"
                  ? "bg-blue-600 text-white"
                  : "bg-slate-800 text-slate-200"
              }`}
            >
              {message.content}
            </div>

          </div>

        ))}

        {loading && (
          <p className="text-sm text-slate-400">Searching the repository...</p>
        )}

      </div>

      {/* Suggested questions */}

      <div className="my-5">

        <p className="mb-3 flex items-center gap-2 text-sm text-slate-400">
          <MessageSquare size={16} />
          Suggested questions
        </p>

        <div className="grid gap-2 sm:grid-cols-2">

          {suggestions.map(text => (

            <button
              key={text}
              type="button"
              onClick={() => setQuestion(text)}
              className="rounded-lg border border-slate-700 p-3 text-left text-sm text-slate-300 hover:border-blue-500 hover:bg-slate-800"
            >
              {text}
            </button>

          ))}

        </div>

      </div>

      {/* Question input */}

      <form
        onSubmit={event => {
          event.preventDefault();
          sendMessage(question);
        }}
        className="flex gap-3"
      >

        <input
          value={question}
          onChange={event =>
            setQuestion(event.target.value)
          }
          placeholder="Ask anything about your codebase..."
          className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-sm outline-none focus:border-blue-500"
        />

        <button
          type="submit"
          disabled={!question.trim() || loading}
          className="rounded-lg bg-blue-600 px-5 hover:bg-blue-500 disabled:opacity-50"
        >
          <Send size={20} />
        </button>

      </form>

      <p className="mt-3 text-xs text-slate-500">
        Answers cite the files and line numbers they are based on.
      </p>

    </section>
  );
}
