"use client";

export default function Sidebar({
  darkMode,
  sidebarOpen,
  onToggleSidebar,
  onToggleDark,
  recentChats,
  onNewChat,
  onSelectChat,
  onDeleteChat,
}) {
  return (
    <aside
      className={`h-screen flex flex-col transition-all duration-300 border-r border-slate-200/80 dark:border-slate-800/80 backdrop-blur-xl bg-slate-100/60 dark:bg-slate-950/40 z-50 ${
        sidebarOpen ? "w-64 px-4 py-4" : "w-0 p-0 overflow-hidden border-r-0"
      }`}
    >
      {/* Sidebar Header */}
      <div className="flex items-center justify-between min-h-[40px] mb-6">
        <div className="flex items-center gap-3">
          {sidebarOpen && (
            <div className="flex items-center gap-2 font-semibold text-slate-800 dark:text-slate-100">
              <div className="bg-gradient-to-br from-violet-600 to-pink-500 p-1.5 rounded-lg text-white">
                <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 2l2.4 7.2L22 12l-7.6 2.8L12 22l-2.4-7.2L2 12l7.6-2.8L12 2z" />
                </svg>
              </div>
              <span className="bg-gradient-to-r from-violet-600 to-pink-500 bg-clip-text text-transparent tracking-tight text-lg">
                JustClick
              </span>
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          {sidebarOpen && (
            <button
              onClick={onToggleDark}
              aria-label="Toggle theme mode"
              type="button"
              className="p-2 rounded-full hover:bg-slate-200/60 dark:hover:bg-slate-800/60 text-slate-600 dark:text-slate-400 transition"
            >
              {darkMode ? (
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
                </svg>
              ) : (
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
                </svg>
              )}
            </button>
          )}

          <button
            className="p-2 rounded-lg hover:bg-slate-200/60 dark:hover:bg-slate-800/60 text-slate-600 dark:text-slate-400 transition"
            type="button"
            onClick={onToggleSidebar}
            aria-label="Toggle sidebar"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>
        </div>
      </div>

      {/* Sidebar Content */}
      {sidebarOpen && (
        <>
          <button
            onClick={onNewChat}
            type="button"
            className="w-full py-2.5 px-4 mb-6 text-sm font-semibold text-white bg-gradient-to-r from-violet-600 to-pink-500 rounded-xl shadow-lg shadow-violet-500/20 hover:opacity-95 transition"
          >
            + New chat
          </button>

          <div className="text-xs font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 mb-2 px-1">
            Recent Logs
          </div>
          
          <ul className="flex-1 overflow-y-auto space-y-1 -mx-2 px-2 scrollbar-none">
            {recentChats.length === 0 ? (
              <li className="text-center text-sm text-slate-400 dark:text-slate-500 italic py-8">
                No recent chats
              </li>
            ) : (
              recentChats.map((chat) => (
                <li
                  key={chat.id}
                  className="group flex items-center justify-between rounded-xl hover:bg-white/60 dark:hover:bg-slate-900/40 p-1.5 transition-all duration-200"
                >
                  <button
                    type="button"
                    onClick={() => onSelectChat(chat)}
                    className="flex-1 text-left px-2 text-sm text-slate-600 dark:text-slate-300 truncate font-medium group-hover:text-violet-600 dark:group-hover:text-pink-400"
                  >
                    {chat.title || `${chat.subject} - ${chat.semester}`}
                  </button>

                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteChat(chat.id);
                    }}
                    aria-label="Delete chat"
                    className="p-1.5 rounded-lg opacity-0 group-hover:opacity-100 text-slate-400 hover:text-pink-600 hover:bg-pink-50 dark:hover:bg-pink-950/30 transition-all duration-200"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                      <path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2M10 11v6M14 11v6" />
                    </svg>
                  </button>
                </li>
              ))
            )}
          </ul>

          {/* User Profile Section - Added here to anchor to bottom */}
          <div className="mt-auto pt-4 border-t border-slate-200/80 dark:border-slate-800/80">
            <div className="flex items-center gap-3 p-2 rounded-xl hover:bg-white/60 dark:hover:bg-slate-900/40 transition cursor-pointer">
              <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-violet-600 to-pink-500 flex items-center justify-center text-white font-bold text-sm shadow-md">
                U
              </div>
              <div className="flex flex-col truncate">
                <span className="text-sm font-semibold text-slate-900 dark:text-white">User Name</span>
                <span className="text-xs text-slate-500">Student Account</span>
              </div>
            </div>
          </div>
        </>
      )}
    </aside>
  );
}