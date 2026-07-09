"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown"; // ← ADD THIS

export default function MainPanel({
  apiBase,
  semesters,
  subjects,
  selectedSemester,
  setSelectedSemester,
  selectedSubject,
  setSelectedSubject,
  sessionId,
  setSessionId,
  messages,
  setMessages,
  recentChats,
  setRecentChats,
  sidebarOpen,
  onToggleSidebar,
}) {
  const [question, setQuestion] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [semesterOpen, setSemesterOpen] = useState(false);
  const [subjectOpen, setSubjectOpen] = useState(false);
  const [thinkingStage, setThinkingStage] = useState(0);

  const chatMessagesRef = useRef(null);
  const semesterRef = useRef(null);
  const subjectRef = useRef(null);

  const quickPrompts = [
    "Make quizzes from this subject",
    "Summarize my notes",
    "Give me important exam topics",
    "Explain this chapter simply",
  ];

  useEffect(() => {
    let interval;
    if (isSending) {
      setThinkingStage(0);
      interval = setInterval(() => {
        setThinkingStage((prev) => (prev < 2 ? prev + 1 : 0));
      }, 2500);
    } else {
      setThinkingStage(0);
    }
    return () => clearInterval(interval);
  }, [isSending]);

  const thinkingMessages = [
    "Searching through semester materials...",
    "Analyzing document context...",
    "Synthesizing your answer...",
  ];

  useEffect(() => {
    if (chatMessagesRef.current) {
      chatMessagesRef.current.scrollTop = chatMessagesRef.current.scrollHeight;
    }
  }, [messages, isSending]);

  useEffect(() => {
    function handleClickOutside(e) {
      if (semesterRef.current && !semesterRef.current.contains(e.target)) {
        setSemesterOpen(false);
      }
      if (subjectRef.current && !subjectRef.current.contains(e.target)) {
        setSubjectOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  async function createChatSession() {
    const res = await fetch(`${apiBase}/api/chat/session`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ semester: selectedSemester, subject: selectedSubject }),
    });
    const data = await res.json();

    if (!data.session_id) {
      throw new Error(data.error || "Failed to create session");
    }

    const newChat = {
      id: data.session_id,
      semester: selectedSemester,
      subject: selectedSubject,
      title: `${selectedSubject} - ${selectedSemester}`,
    };
    setSessionId(data.session_id);

    setRecentChats((prev) => {
      const exists = prev.find((chat) => chat.id === data.session_id);
      if (exists) return prev;
      return [newChat, ...prev];
    });
    return data.session_id;
  }

  async function handleSend(customQuestion) {
    if (isSending) return;
    const finalQuestion =
      typeof customQuestion === "string" ? customQuestion.trim() : question.trim();
    if (!selectedSemester || !selectedSubject || !finalQuestion) return;

    setIsSending(true);
    setQuestion("");

    try {
      let activeSessionId = sessionId;
      if (!activeSessionId) {
        activeSessionId = await createChatSession();
      }

      setMessages((prev) => [...prev, { role: "user", content: finalQuestion }]);
      const res = await fetch(`${apiBase}/api/chat/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: activeSessionId,
          semester: selectedSemester,
          subject: selectedSubject,
          question: finalQuestion,
        }),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to get answer");

      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.answer || "No answer returned." },
      ]);
    } catch (err) {
      console.error("send error", err);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Something went wrong. Please try again." },
      ]);
    } finally {
      setIsSending(false);
    }
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  return (
    <main className="flex-1 flex flex-col h-full bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 relative transition-colors duration-300">
      {/* Header */}
      <div className="h-14 flex items-center px-6 border-b border-slate-200/80 dark:border-slate-800/80 backdrop-blur-md bg-white/50 dark:bg-slate-900/50 sticky top-0 z-40">
        {!sidebarOpen && (
          <button
            className="p-2 rounded-lg text-xl hover:bg-slate-200/60 dark:hover:bg-slate-800/60 transition"
            type="button"
            onClick={onToggleSidebar}
            aria-label="Show sidebar"
          >
            ☰
          </button>
        )}
      </div>

      {/* Message Area */}
      <div ref={chatMessagesRef} className="flex-1 overflow-y-auto p-6 space-y-6 scrollbar-thin">
        {messages.length === 0 && !isSending ? (
          <div className="max-w-2xl mx-auto text-center pt-16 space-y-6">
            <h3 className="text-4xl font-extrabold tracking-tight bg-gradient-to-r from-violet-600 to-pink-500 bg-clip-text text-transparent animate-gradient">
              Hello, welcome to JustClick
            </h3>
            <p className="text-slate-500 dark:text-slate-400 text-lg">
              Select semester and subject, then ask your question.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-4">
              {quickPrompts.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => handleSend(prompt)}
                  disabled={!selectedSemester || !selectedSubject}
                  className="p-4 text-left rounded-2xl border border-slate-200/60 dark:border-slate-800/60 bg-white/70 dark:bg-slate-900/70 hover:bg-violet-50/50 dark:hover:bg-violet-950/20 hover:border-violet-400 dark:hover:border-violet-500 hover:shadow-md backdrop-blur-md transition-all duration-300 disabled:opacity-40 disabled:pointer-events-none group flex justify-between items-center"
                >
                  <span className="font-medium text-slate-700 dark:text-slate-300 group-hover:text-violet-600 dark:group-hover:text-violet-400">
                    {prompt}
                  </span>
                  <span className="text-xl text-slate-400 group-hover:translate-x-1 group-hover:-translate-y-1 transition-transform">
                    ↗
                  </span>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto space-y-6">
            {messages.map((msg, index) => (
              <div
                key={index}
                className={`flex flex-col w-full ${
                  msg.role === "user" ? "items-end" : "items-start"
                }`}
              >
                {/* ── Sender label ── */}
                <span className="text-xs font-semibold text-slate-400 mb-1 px-1">
                  {msg.role === "user" ? "You" : "JustClick AI"}
                </span>

                {/* ── Bubble ── */}
                <div
                  className={`max-w-[85%] px-4 py-3 rounded-2xl border backdrop-blur-md shadow-sm text-sm sm:text-base leading-relaxed ${
                    msg.role === "user"
                      ? "bg-gradient-to-br from-violet-600 to-indigo-600 text-white border-transparent shadow-violet-500/10 rounded-tr-none"
                      : // ↓ prose classes make markdown headings, lists, bold, code look great
                        "bg-white/80 dark:bg-slate-900/80 text-slate-800 dark:text-slate-200 border-slate-200/60 dark:border-slate-800/60 rounded-tl-none prose prose-sm prose-slate dark:prose-invert max-w-none prose-p:my-1 prose-li:my-0.5 prose-headings:mt-3 prose-headings:mb-1"
                  }`}
                >
                  {/* ── KEY CHANGE: render assistant markdown, user plain text ── */}
                  {msg.role === "assistant" ? (
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  ) : (
                    msg.content
                  )}
                </div>
              </div>
            ))}

            {/* Thinking animation bubble */}
            {isSending && (
              <div className="flex justify-start">
                <div className="max-w-[85%] w-full sm:w-[450px] px-5 py-4 rounded-2xl border border-slate-200/60 dark:border-slate-800/60 bg-white/80 dark:bg-slate-900/80 shadow-sm backdrop-blur-md space-y-3">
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

                  <div className="h-1 w-full bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden relative">
                    <div
                      className="absolute top-0 bottom-0 left-0 w-full animate-pulse"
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
          </div>
        )}
      </div>

      {/* Input area */}
      <div className="p-4 sm:p-6 max-w-3xl w-full mx-auto sticky bottom-0 z-30">
        <div className="rounded-3xl p-3 border border-slate-200/80 dark:border-slate-800/80 bg-white/70 dark:bg-slate-900/70 shadow-xl backdrop-blur-xl flex flex-col space-y-3">
          {/* Dropdown selectors */}
          <div className="flex flex-wrap gap-2 px-1">
            {/* Semester */}
            <div className="relative" ref={semesterRef}>
              <button
                type="button"
                onClick={() => {
                  setSemesterOpen(!semesterOpen);
                  setSubjectOpen(false);
                }}
                className="px-3 py-1.5 rounded-full text-xs font-medium border border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-slate-950/90 hover:bg-slate-100 dark:hover:bg-slate-800 transition flex items-center gap-1.5"
              >
                <span>{selectedSemester || "Semester"}</span>
                <span
                  className={`transition-transform duration-200 ${semesterOpen ? "rotate-180" : ""}`}
                >
                  ▾
                </span>
              </button>

              {semesterOpen && (
                <div className="absolute bottom-full mb-2 left-0 w-48 max-h-60 overflow-y-auto rounded-xl border border-slate-200 dark:border-slate-800 bg-white/95 dark:bg-slate-900/95 shadow-lg backdrop-blur-md p-1 space-y-0.5 z-50">
                  {semesters.length === 0 ? (
                    <div className="px-3 py-2 text-xs text-slate-400 italic">No semesters</div>
                  ) : (
                    semesters.map((sem) => (
                      <button
                        key={sem}
                        type="button"
                        onClick={() => {
                          setSelectedSemester(sem);
                          setSelectedSubject("");
                          setSemesterOpen(false);
                        }}
                        className={`w-full text-left px-3 py-2 text-xs rounded-lg transition ${
                          selectedSemester === sem
                            ? "bg-violet-600 text-white"
                            : "hover:bg-slate-100 dark:hover:bg-slate-800"
                        }`}
                      >
                        {sem}
                      </button>
                    ))
                  )}
                </div>
              )}
            </div>

            {/* Subject */}
            <div className="relative" ref={subjectRef}>
              <button
                type="button"
                disabled={!selectedSemester}
                onClick={() => {
                  setSubjectOpen(!subjectOpen);
                  setSemesterOpen(false);
                }}
                className="px-3 py-1.5 rounded-full text-xs font-medium border border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-slate-950/90 hover:bg-slate-100 dark:hover:bg-slate-800 transition flex items-center gap-1.5 disabled:opacity-40 disabled:pointer-events-none"
              >
                <span>{selectedSubject || "Subject"}</span>
                <span
                  className={`transition-transform duration-200 ${subjectOpen ? "rotate-180" : ""}`}
                >
                  ▾
                </span>
              </button>

              {subjectOpen && (
                <div className="absolute bottom-full mb-2 left-0 w-56 max-h-60 overflow-y-auto rounded-xl border border-slate-200 dark:border-slate-800 bg-white/95 dark:bg-slate-900/95 shadow-lg backdrop-blur-md p-1 space-y-0.5 z-50">
                  {subjects.length === 0 ? (
                    <div className="px-3 py-2 text-xs text-slate-400 italic">No subjects</div>
                  ) : (
                    subjects.map((sub) => (
                      <button
                        key={sub}
                        type="button"
                        onClick={() => {
                          setSelectedSubject(sub);
                          setSubjectOpen(false);
                        }}
                        className={`w-full text-left px-3 py-2 text-xs rounded-lg transition ${
                          selectedSubject === sub
                            ? "bg-violet-600 text-white"
                            : "hover:bg-slate-100 dark:hover:bg-slate-800"
                        }`}
                      >
                        {sub}
                      </button>
                    ))
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Textarea + send */}
          <div className="flex items-end gap-2 bg-slate-50 dark:bg-slate-950 rounded-2xl p-2 border border-slate-200/50 dark:border-slate-800/50">
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask anything about your subject..."
              disabled={isSending}
              rows={1}
              className="flex-1 max-h-36 min-h-[24px] bg-transparent resize-none border-0 focus:ring-0 outline-none text-sm sm:text-base px-2 py-1 placeholder-slate-400 dark:placeholder-slate-500 overflow-y-auto"
            />

            <button
              type="button"
              onClick={() => handleSend()}
              disabled={isSending || !selectedSemester || !selectedSubject || !question.trim()}
              className="p-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 text-white hover:opacity-95 shadow-md shadow-violet-500/10 transition disabled:opacity-30 disabled:pointer-events-none flex items-center justify-center min-w-[40px] min-h-[40px]"
            >
              {isSending ? (
                <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                <svg
                  className="w-5 h-5 transform rotate-45 -translate-x-0.5 translate-y-0.5"
                  fill="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
                </svg>
              )}
            </button>
          </div>
        </div>
      </div>
    </main>
  );
}