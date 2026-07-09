"use client";

import { useEffect, useState } from "react";
import Sidebar from "../components/Sidebar";
import MainPanel from "../components/MainPanel";

const API_BASE = "http://127.0.0.1:5000";

export default function Home() {
  const [darkMode, setDarkMode] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const [semesters, setSemesters] = useState([]);
  const [subjects, setSubjects] = useState([]);

  const [selectedSemester, setSelectedSemester] = useState("");
  const [selectedSubject, setSelectedSubject] = useState("");

  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [recentChats, setRecentChats] = useState([]);

  useEffect(() => {
    fetch(`${API_BASE}/api/semesters`)
      .then((res) => res.json())
      .then((data) => setSemesters(data || []))
      .catch((err) => console.error("semesters error", err));
  }, []);

  useEffect(() => {
    if (!selectedSemester) {
      setSubjects([]);
      return;
    }

    fetch(`${API_BASE}/api/subjects?semester=${selectedSemester}`)
      .then((res) => res.json())
      .then((data) => setSubjects(data || []))
      .catch((err) => console.error("subjects error", err));
  }, [selectedSemester]);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
  }, [darkMode]);

  useEffect(() => {
    const savedChats = localStorage.getItem("recentChats");
    const savedTheme = localStorage.getItem("darkMode");
    const savedSidebar = localStorage.getItem("sidebarOpen");

    if (savedChats) {
      try { setRecentChats(JSON.parse(savedChats)); } catch (err) { console.error(err); }
    }
    if (savedTheme) setDarkMode(savedTheme === "true");
    if (savedSidebar) setSidebarOpen(savedSidebar === "true");
  }, []);

  useEffect(() => { localStorage.setItem("recentChats", JSON.stringify(recentChats)); }, [recentChats]);
  useEffect(() => { localStorage.setItem("darkMode", String(darkMode)); }, [darkMode]);
  useEffect(() => { localStorage.setItem("sidebarOpen", String(sidebarOpen)); }, [sidebarOpen]);

  function handleNewChat() {
    setSessionId(null);
    setMessages([]);
  }

  async function handleSelectChat(chat) {
    setSelectedSemester(chat.semester);
    setSelectedSubject(chat.subject);
    setSessionId(chat.id);
    setMessages([]);
    try {
      const res = await fetch(`${API_BASE}/api/chat/history?session_id=${chat.id}`);
      const data = await res.json();
      if (Array.isArray(data)) setMessages(data);
    } catch (err) {
      console.error(err);
    }
  }
async function handleDeleteChat(chatId) {
    // 1. Send the DELETE request to your Flask backend
    try {
      const response = await fetch(`${API_BASE}/api/chat/session/${chatId}`, {
        method: "DELETE",
      });

      if (response.ok) {
        // 2. Only if the backend successfully deleted it, update UI state
        const updatedChats = recentChats.filter((chat) => chat.id !== chatId);
        setRecentChats(updatedChats);
        
        if (updatedChats.length === 0) localStorage.removeItem("recentChats");

        // 3. Clear current view if it was the deleted chat
        if (sessionId === chatId) {
          setSessionId(null);
          setMessages([]);
          setSelectedSemester("");
          setSelectedSubject("");
        }
      } else {
        console.error("Server failed to delete the chat.");
        alert("Could not delete the chat from the database.");
      }
    } catch (err) {
      console.error("Network error:", err);
    }
  }

  return (
    <div className="w-screen h-screen flex bg-slate-50 dark:bg-slate-950 overflow-hidden font-sans">
      <Sidebar
        darkMode={darkMode}
        sidebarOpen={sidebarOpen}
        onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
        onToggleDark={() => setDarkMode(!darkMode)}
        recentChats={recentChats}
        onNewChat={handleNewChat}
        onSelectChat={handleSelectChat}
        onDeleteChat={handleDeleteChat}
      />

      <MainPanel
        apiBase={API_BASE}
        semesters={semesters}
        subjects={subjects}
        selectedSemester={selectedSemester}
        setSelectedSemester={setSelectedSemester}
        selectedSubject={selectedSubject}
        setSelectedSubject={setSelectedSubject}
        sessionId={sessionId}
        setSessionId={setSessionId}
        messages={messages}
        setMessages={setMessages}
        recentChats={recentChats}
        setRecentChats={setRecentChats}
        sidebarOpen={sidebarOpen}
        onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
      />
    </div>
  );
}