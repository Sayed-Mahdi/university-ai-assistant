"use client";

import { FormEvent, useState } from "react";

type Citation = {
  source: string;
  chunk_id: string;
  score: number;
  text: string;
};

type Message = {
  role: "user" | "assistant";
  text: string;
  citations?: Citation[];
};

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const suggestions = [
  "When is the Fall application deadline?",
  "What documents do graduate applicants need?",
  "What financial aid is available?",
  "Can international students apply for housing?",
];

export default function Home() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      text: "Hello. Ask me about university admissions, tuition, housing, or academic support.",
    },
  ]);

  async function askQuestion(value: string) {
    const text = value.trim();

    if (!text || loading) return;

    setMessages((current) => [
      ...current,
      { role: "user", text },
    ]);
    setQuestion("");
    setError("");
    setLoading(true);

    try {
      const response = await fetch(
        `${API_URL}/api/v1/chat`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            question: text,
            top_k: 3,
          }),
        },
      );

      if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`);
      }

      const result = await response.json();

      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          text: result.answer,
          citations: result.citations,
        },
      ]);
    } catch {
      setError(
        "The assistant is unavailable. Check that all Docker services are running.",
      );
    } finally {
      setLoading(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void askQuestion(question);
  }

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <div className="mx-auto flex min-h-screen max-w-7xl">
        <aside className="hidden w-80 border-r border-white/10 bg-slate-900/70 p-8 lg:block">
          <div className="mb-12">
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-600 text-xl font-bold">
              U
            </div>
            <h1 className="text-xl font-semibold">
              University AI
            </h1>
            <p className="mt-2 text-sm text-slate-400">
              GPU-powered student assistance
            </p>
          </div>

          <p className="mb-4 text-xs font-semibold uppercase tracking-widest text-slate-500">
            Suggested questions
          </p>

          <div className="space-y-3">
            {suggestions.map((suggestion) => (
              <button
                key={suggestion}
                onClick={() => void askQuestion(suggestion)}
                className="w-full rounded-xl border border-white/10 bg-white/5 p-3 text-left text-sm text-slate-300 transition hover:border-blue-400/50 hover:bg-blue-500/10"
              >
                {suggestion}
              </button>
            ))}
          </div>

          <div className="mt-12 rounded-2xl border border-emerald-400/20 bg-emerald-400/5 p-4">
            <div className="flex items-center gap-2 text-sm text-emerald-300">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              GPU inference active
            </div>
            <p className="mt-2 text-xs text-slate-500">
              Qwen · CUDA · RTX 5090
            </p>
          </div>
        </aside>

        <section className="flex min-h-screen flex-1 flex-col">
          <header className="border-b border-white/10 px-6 py-5">
            <h2 className="text-lg font-semibold">
              Student Assistant
            </h2>
            <p className="text-sm text-slate-500">
              Grounded in official university information
            </p>
          </header>

          <div className="flex-1 overflow-y-auto px-4 py-8 sm:px-8">
            <div className="mx-auto max-w-3xl space-y-6">
              {messages.map((message, index) => (
                <div
                  key={index}
                  className={
                    message.role === "user"
                      ? "flex justify-end"
                      : "flex justify-start"
                  }
                >
                  <div
                    className={
                      message.role === "user"
                        ? "max-w-[85%] rounded-2xl rounded-br-md bg-blue-600 px-5 py-4"
                        : "max-w-[90%] rounded-2xl rounded-bl-md border border-white/10 bg-slate-900 px-5 py-4"
                    }
                  >
                    <p className="leading-7">{message.text}</p>

                    {message.citations?.map((citation) => (
                      <details
                        key={citation.chunk_id}
                        className="mt-4 rounded-xl bg-black/20 p-3 text-sm"
                      >
                        <summary className="cursor-pointer text-blue-300">
                          {citation.source} · similarity{" "}
                          {citation.score.toFixed(3)}
                        </summary>
                        <p className="mt-3 leading-6 text-slate-400">
                          {citation.text}
                        </p>
                      </details>
                    ))}
                  </div>
                </div>
              ))}

              {loading && (
                <div className="flex justify-start">
                  <div className="rounded-2xl border border-white/10 bg-slate-900 px-5 py-4 text-slate-400">
                    Searching sources and generating an answer…
                  </div>
                </div>
              )}

              {error && (
                <div className="rounded-xl border border-red-400/30 bg-red-400/10 p-4 text-red-300">
                  {error}
                </div>
              )}
            </div>
          </div>

          <footer className="border-t border-white/10 p-4 sm:p-6">
            <form
              onSubmit={submit}
              className="mx-auto flex max-w-3xl gap-3"
            >
              <input
                value={question}
                onChange={(event) =>
                  setQuestion(event.target.value)
                }
                placeholder="Ask a university question…"
                disabled={loading}
                className="min-w-0 flex-1 rounded-2xl border border-white/10 bg-slate-900 px-5 py-4 outline-none focus:border-blue-500"
              />

              <button
                type="submit"
                disabled={loading || !question.trim()}
                className="rounded-2xl bg-blue-600 px-6 py-4 font-medium hover:bg-blue-500 disabled:opacity-40"
              >
                Send
              </button>
            </form>
          </footer>
        </section>
      </div>
    </main>
  );
}