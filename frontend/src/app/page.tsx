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

const API_URL = "";

const suggestions = [
  "What are the graduate application requirements?",
  "Does Clarkson have a graduate application deadline?",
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
      text:
        "Welcome to Knight Bot. I can help you find information about Clarkson University admissions, academics, tuition, financial aid, housing, and student life.",
    },
  ]);

  async function askQuestion(value: string) {
    const text = value.trim();

    if (!text || loading) return;

    const history = messages
      .slice(1)
      .slice(-10)
      .map(({ role, text }) => ({
        role,
        text,
      }));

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
          history,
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
          citations: result.citations ?? [],
        },
      ]);
    } catch {
      setError(
        "Knight Bot could not process that request. Please try again in a moment.",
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
        {/* Sidebar */}
        <aside className="hidden w-80 flex-col bg-[#004E42] p-8 text-white lg:flex">
          <div>
            <div className="flex items-center gap-4">
              <div className="flex h-14 w-14 items-center justify-center overflow-hidden rounded-2xl border-2 border-[#FFCD00] bg-white shadow-lg">
                <img
                  src="/knight-bot-logo.png"
                  alt="Knight Bot"
                  className="h-full w-full object-cover"
                />
              </div>
              <div>
                <h1 className="text-2xl font-bold">Knight Bot</h1>
                <p className="text-sm text-white/60">
                  Clarkson University
                </p>
              </div>
            </div>

            <div className="mb-10 mt-8 h-1 w-16 rounded-full bg-[#FFCD00]" />

            <p className="mb-4 text-xs font-bold uppercase tracking-[0.2em] text-[#FFCD00]">
              Try asking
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

          <div className="mt-auto rounded-2xl border border-[#FFCD00]/30 bg-black/10 p-5">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#FFCD00]">
              <span
                className={`h-2.5 w-2.5 rounded-full ${loading
                  ? "animate-pulse bg-[#FFCD00]"
                  : "bg-[#FFCD00]"
                  }`}
              />
              {loading ? "Processing request" : "System ready"}
            </div>

            <p className="mt-3 text-xs leading-5 text-white/55">
              Grounded in Clarkson University sources
              <br />
              Semantic RAG · Qwen · CUDA
            </p>
          </div>
        </aside>

        {/* Main */}
        <section className="flex min-h-screen flex-1 flex-col">
          {/* Header */}
          <header className="border-b border-[#004E42]/10 bg-white px-5 py-4 shadow-sm sm:px-8">
            <div className="mx-auto flex max-w-4xl items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center overflow-hidden rounded-xl border-2 border-[#FFCD00] bg-white lg:hidden">
                  <img
                    src="/knight-bot-logo.png"
                    alt="Knight Bot"
                    className="h-full w-full object-cover"
                  />
                </div>

                <div>
                  <h2 className="text-xl font-bold text-[#004E42]">
                    Knight Bot
                  </h2>

                  <p className="text-xs text-slate-500 sm:text-sm">
                    Clarkson University AI Assistant
                  </p>
                </div>
              </div>

              <div className="hidden items-center gap-2 rounded-full border border-[#004E42]/10 bg-[#004E42]/5 px-4 py-2 text-xs font-semibold text-[#004E42] sm:flex">
                <span className="h-2 w-2 rounded-full bg-[#FFCD00]" />
                Grounded in Clarkson sources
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
                        ? "max-w-[88%] rounded-3xl rounded-br-md bg-[#004E42] px-6 py-4 text-white shadow-md"
                        : "max-w-[92%] rounded-3xl rounded-bl-md border border-[#004E42]/10 bg-white px-6 py-5 text-slate-800 shadow-sm"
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

                    {message.citations &&
                      message.citations.length > 0 && (
                        <div className="mt-5 border-t border-[#004E42]/10 pt-4">
                          <p className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-400">
                            Sources
                          </p>

                          <div className="space-y-2">
                            {message.citations.map((citation) => (
                              <details
                                key={citation.chunk_id}
                                className="rounded-2xl border border-[#004E42]/10 bg-[#F7F6F0] p-4"
                              >
                                <summary className="cursor-pointer list-none font-semibold text-[#004E42]">
                                  <div className="flex items-center justify-between gap-4">
                                    <span className="text-sm">
                                      Official Clarkson source
                                    </span>

                                    <span className="shrink-0 rounded-full bg-white px-2.5 py-1 text-[10px] font-semibold text-slate-500">
                                      {citation.score.toFixed(3)}
                                    </span>
                                  </div>
                                </summary>

                                <div className="mt-3">
                                  <p className="break-words text-xs leading-5 text-slate-500">
                                    {citation.source}
                                  </p>

                                  <p className="mt-3 whitespace-pre-wrap text-xs leading-6 text-slate-600">
                                    {citation.text}
                                  </p>

                                  {citation.url && (
                                    <a
                                      href={citation.url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className="mt-4 inline-flex items-center rounded-xl bg-[#FFCD00] px-4 py-2 text-xs font-bold text-[#004E42] transition hover:-translate-y-0.5 hover:shadow-md"
                                    >
                                      View official Clarkson source
                                      <span className="ml-2">↗</span>
                                    </a>
                                  )}
                                </div>
                              </details>
                            ))}
                          </div>
                        </div>
                      )}
                  </div>
                </div>
              ))}

              {loading && (
                <div className="flex justify-start">
                  <div className="rounded-3xl rounded-bl-md border border-[#004E42]/10 bg-white px-6 py-5 shadow-sm">
                    <div className="flex items-center gap-3">
                      <div className="flex gap-1">
                        <span className="h-2 w-2 animate-bounce rounded-full bg-[#004E42]" />
                        <span
                          className="h-2 w-2 animate-bounce rounded-full bg-[#004E42]"
                          style={{ animationDelay: "120ms" }}
                        />
                        <span
                          className="h-2 w-2 animate-bounce rounded-full bg-[#004E42]"
                          style={{ animationDelay: "240ms" }}
                        />
                      </div>

                      <span className="text-sm text-slate-500">
                        Knight Bot is searching Clarkson sources...
                      </span>
                    </div>
                  </div>
                </div>
              )}

              {error && (
                <div className="rounded-2xl border border-red-200 bg-red-50 px-5 py-4 text-sm text-red-700">
                  {error}
                </div>
              )}
            </div>
          </div>

          {/* Composer */}
          <div className="border-t border-[#004E42]/10 bg-white px-4 py-5 sm:px-8">
            <form
              onSubmit={submit}
              className="mx-auto max-w-4xl"
            >
              <div className="flex items-end gap-3 rounded-2xl border border-[#004E42]/15 bg-[#F7F6F0] p-2 shadow-sm transition focus-within:border-[#004E42]/40 focus-within:shadow-md">
                <textarea
                  value={question}
                  onChange={(event) =>
                    setQuestion(event.target.value)
                  }
                  onKeyDown={(event) => {
                    if (
                      event.key === "Enter" &&
                      !event.shiftKey
                    ) {
                      event.preventDefault();
                      void askQuestion(question);
                    }
                  }}
                  placeholder="Ask Knight Bot about Clarkson..."
                  rows={1}
                  disabled={loading}
                  className="max-h-32 min-h-12 flex-1 resize-none bg-transparent px-4 py-3 text-sm outline-none placeholder:text-slate-400 disabled:cursor-not-allowed"
                />

                <button
                  type="submit"
                  disabled={loading || !question.trim()}
                  className="rounded-xl bg-[#004E42] px-5 py-3 text-sm font-bold text-white transition hover:bg-[#003c33] disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {loading ? "..." : "Ask"}
                </button>
              </div>

              <p className="mt-3 text-center text-[11px] text-slate-400">
                Knight Bot uses retrieved Clarkson University sources
                to ground its responses.
              </p>
            </form>
          </div>
        </section>
      </div>
    </main>
  );
}
