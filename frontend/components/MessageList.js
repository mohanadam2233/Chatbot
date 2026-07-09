"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";

export default function MessageList({ messages, loading }) {
  const endRef = useRef(null);
  const [thinkingStage, setThinkingStage] = useState(0);

  const thinkingMessages = [
    "Searching through semester materials...",
    "Analyzing document context...",
    "Synthesizing your answer...",
  ];

  useEffect(() => {
    let interval;
    if (loading) {
      setThinkingStage(0);
      interval = setInterval(() => {
        setThinkingStage((prev) => (prev < 2 ? prev + 1 : 0));
      }, 2500);
    }
    return () => clearInterval(interval);
  }, [loading]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  if (messages.length === 0 && !loading) return null;

  return (
    <section className="flex-1 w-full max-w-3xl mx-auto px-4 py-6 space-y-6 overflow-y-auto">
      {messages.map((m, idx) => (
        <div
          key={idx}
          className={`flex flex-col w-full ${
            m.role === "user" ? "items-end" : "items-start"
          }`}
        >
          {/* Sender label */}
          <span className="text-xs font-semibold text-slate-400 mb-1 px-1">
            {m.role === "user" ? "You" : "JustClick AI"}
          </span>

          {/* Bubble */}
          <div
            className={`max-w-[85%] px-4 py-3 rounded-2xl shadow-sm text-sm sm:text-base leading-relaxed ${
              m.role === "user"
                ? "bg-gradient-to-br from-violet-600 to-indigo-600 text-white border-transparent shadow-violet-500/10 rounded-tr-none"
                : "bg-white/80 dark:bg-slate-900/80 text-slate-800 dark:text-slate-200 border border-slate-200/60 dark:border-slate-800/60 rounded-tl-none prose prose-sm prose-slate dark:prose-invert max-w-none prose-p:my-1 prose-li:my-0.5 prose-headings:mt-3 prose-headings:mb-1"
            }`}
          >
            {m.role === "assistant" ? (
              <ReactMarkdown>{m.content}</ReactMarkdown>
            ) : (
              m.content
            )}
          </div>
        </div>
      ))}

      {/* Thinking animation bubble */}
      {loading && (
        <div className="flex flex-col items-start w-full">
          <span className="text-xs font-semibold text-slate-400 mb-1 px-1">
            JustClick AI
          </span>
          <div className="max-w-[85%] w-full sm:w-[450px] px-5 py-4 rounded-2xl border border-slate-200/60 dark:border-slate-800/60 bg-white/80 dark:bg-slate-900/80 shadow-sm backdrop-blur-md rounded-tl-none space-y-3">
            <div className="flex items-center gap-2 text-sm font-semibold tracking-wide bg-gradient-to-r from-violet-600 to-pink-500 bg-clip-text text-transparent">
              <svg
                className="w-4 h-4 animate-spin text-indigo-500"
                viewBox="0 0 24 24"
                fill="none"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
              <span>JustClick AI</span>
            </div>

            <div className="h-1 w-full bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
              <div
                className="h-full w-full animate-pulse"
                style={{
                  backgroundImage:
                    "linear-gradient(90deg, rgba(124,58,237,1) 0%, rgba(99,102,241,1) 50%, rgba(34,211,238,1) 100%)",
                }}
              />
            </div>

            <p className="text-xs text-slate-500 dark:text-slate-400 italic">
              {thinkingMessages[thinkingStage]}
            </p>
          </div>
        </div>
      )}

      <div ref={endRef} />
    </section>
  );
}