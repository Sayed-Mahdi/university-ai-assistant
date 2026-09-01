"use client";

import { FormEvent, useState } from "react";

type Citation = {
  source: string;
  url: string | null;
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
  "Does Clarkson have a graduate application deadline?",
  "What documents are required for graduate admission?",
  "How much is graduate tuition?",
  "What housing options are available?",
];

export default function Home() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      text: "Welcome to Knight Bot. Ask me about Clarkson admissions, tuition, financial aid, housing, or academic programs.",
    },
  ]);

  async function askQuestion(value: string) {
    const text = value.trim();

    if (!text || loading) {
      return;
    }

    setMessages((current) => [
      ...current,
      {
        role: "user",
        text,
      },
    ]);

    setQuestion("");
    setError("");
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/v1/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: text,
          top_k: 3,
        }),
      });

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
        "Knight Bot is unavailable. Check that all Docker services are running.",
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
    <main className="min-h-screen bg-[#F7F6F0] text-slate-900">
      <div className="mx-auto flex min-h-screen max-w-[1600px]">
        {/* Desktop sidebar */}
        <aside className="hidden w-80 flex-col bg-[#004E42] p-8 text-white lg:flex">
          <div>
            <div className="mb-8 flex items-center gap-4">
              {/* Clarkson CU monogram */}
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl border-2 border-[#FFCD00] bg-white shadow-lg">
                <span className="text-xl font-black italic tracking-[-0.08em] text-[#004E42]">
                  CU
                </span>
              </div>

              <div>
                <h1 className="text-2xl font-bold">Knight Bot</h1>

                <p className="text-sm text-white/60">
                  Clarkson University
                </p>
              </div>
            </div>

            <div className="mb-10 h-1 w-16 rounded-full bg-[#FFCD00]" />

            <p className="mb-4 text-xs font-bold uppercase tracking-[0.2em] text-[#FFCD00]">
              Ask Knight Bot
            </p>

            <div className="space-y-3">
              {suggestions.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  onClick={() => void askQuestion(suggestion)}
                  disabled={loading}
                  className="w-full rounded-xl border border-white/15 bg-white/5 p-4 text-left text-sm leading-5 text-white/80 transition hover:border-[#FFCD00]/70 hover:bg-white/10 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-auto rounded-2xl border border-[#FFCD00]/30 bg-black/10 p-4">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#FFCD00]">
              <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-[#FFCD00]" />
              GPU systems online
            </div>

            <p className="mt-2 text-xs leading-5 text-white/50">
              Qwen · CUDA · Semantic RAG
              <br />
              RTX 5090 acceleration
            </p>
          </div>
        </aside>

        {/* Main content */}
        <section className="flex min-h-screen flex-1 flex-col">
          <header className="border-b border-[#004E42]/10 bg-white px-6 py-5 shadow-sm sm:px-10">
            <div className="mx-auto flex max-w-4xl items-center justify-between">
              <div className="flex items-center gap-3">
                {/* Mobile Clarkson CU monogram */}
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border-2 border-[#FFCD00] bg-[#004E42] lg:hidden">
                  <span className="text-sm font-black italic tracking-[-0.08em] text-[#FFCD00]">
                    CU
                  </span>
                </div>

                <div>
                  <h2 className="text-xl font-bold text-[#004E42]">
                    Knight Bot
                  </h2>

                  <p className="text-sm text-slate-500">
                    Official-source Clarkson assistant
                  </p>
                </div>
              </div>

              <div className="hidden rounded-full bg-[#004E42]/5 px-4 py-2 text-xs font-semibold text-[#004E42] sm:block">
                Grounded AI
              </div>
            </div>
          </header>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto px-4 py-8 sm:px-8">
            <div className="mx-auto max-w-4xl space-y-6">
              {messages.map((message, index) => (
                <div
                  key={`${message.role}-${index}`}
                  className={
                    message.role === "user"
                      ? "flex justify-end"
                      : "flex justify-start"
                  }
                >
                  <div
                    className={
                      message.role === "user"
                        ? "max-w-[85%] rounded-3xl rounded-br-md bg-[#004E42] px-6 py-4 text-white shadow-md"
                        : "max-w-[90%] rounded-3xl rounded-bl-md border border-[#004E42]/10 bg-white px-6 py-5 text-slate-800 shadow-sm"
                    }
                  >
                    {message.role === "assistant" && (
                      <div className="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-[#004E42]">
                        <span className="h-2 w-2 rounded-full bg-[#FFCD00]" />
                        Knight Bot
                      </div>
                    )}

                    <p className="whitespace-pre-wrap leading-7">
                      {message.text}
                    </p>

                    {message.citations?.map((citation) => (
                      <details
                        key={citation.chunk_id}
                        className="mt-4 rounded-2xl border border-[#004E42]/10 bg-[#F7F6F0] p-4 text-sm"
                      >
                        <summary className="cursor-pointer font-semibold text-[#004E42]">
                          Official Clarkson source · similarity{" "}
                          {citation.score.toFixed(3)}
                        </summary>

                        <p className="mt-2 break-words text-xs text-slate-500">
                          {citation.source}
                        </p>

                        <p className="mt-3 whitespace-pre-wrap leading-6 text-slate-600">
                          {citation.text}
                        </p>

                        {citation.url && (
                          <a
                            href={citation.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="mt-4 inline-flex items-center gap-2 rounded-xl bg-[#FFCD00] px-4 py-2 font-bold text-[#004E42] transition hover:-translate-y-0.5 hover:shadow-md"
                          >
                            View official Clarkson page
                            <span aria-hidden="true">↗</span>
                          </a>
                        )}
                      </details>
                    ))}
                  </div>
                </div>
              ))}

              {loading && (
                <div className="flex justify-start">
                  <div className="rounded-3xl rounded-bl-md border border-[#004E42]/10 bg-white px-6 py-5 shadow-sm">
                    <div className="flex items-center gap-3 text-[#004E42]">
                      <span className="h-2 w-2 animate-bounce rounded-full bg-[#FFCD00]" />

                      <span className="h-2 w-2 animate-bounce rounded-full bg-[#FFCD00] [animation-delay:150ms]" />

                      <span className="h-2 w-2 animate-bounce rounded-full bg-[#FFCD00] [animation-delay:300ms]" />

                      <span className="ml-2 text-sm">
                        Searching Clarkson sources…
                      </span>
                    </div>
                  </div>
                </div>
              )}

              {error && (
                <div className="rounded-2xl border border-red-300 bg-red-50 p-4 text-red-700">
                  {error}
                </div>
              )}
            </div>
          </div>

          {/* Question input */}
          <footer className="border-t border-[#004E42]/10 bg-white p-4 sm:p-6">
            <form
              onSubmit={submit}
              className="mx-auto flex max-w-4xl gap-3"
            >
              <input
                value={question}
                onChange={(event) =>
                  setQuestion(event.target.value)
                }
                placeholder="Ask Knight Bot about Clarkson…"
                disabled={loading}
                aria-label="Ask Knight Bot a question"
                className="min-w-0 flex-1 rounded-2xl border-2 border-[#004E42]/15 bg-[#F7F6F0] px-5 py-4 outline-none transition placeholder:text-slate-400 focus:border-[#004E42] disabled:cursor-not-allowed disabled:opacity-60"
              />

              <button
                type="submit"
                disabled={loading || !question.trim()}
                className="rounded-2xl bg-[#FFCD00] px-7 py-4 font-bold text-[#004E42] shadow-sm transition hover:-translate-y-0.5 hover:shadow-md disabled:translate-y-0 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {loading ? "Wait" : "Ask"}
              </button>
            </form>

            <p className="mx-auto mt-3 max-w-4xl text-center text-xs text-slate-400">
              Knight Bot can make mistakes. Verify important information
              using the cited Clarkson source.
            </p>
          </footer>
        </section>
      </div>
    </main>
  );
}