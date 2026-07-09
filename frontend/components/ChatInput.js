"use client";

export default function ChatInput({
  value,
  onChange,
  onSend,
  disabled,
  placeholder,
  selectedSemester,
  selectedSubject,
}) {
  const handleSubmit = (e) => {
    e.preventDefault();
    if (!value.trim() || disabled) return;
    onSend(e);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <form 
      className="w-full max-w-3xl mx-auto p-4 sm:p-6 sticky bottom-0 z-30"
      onSubmit={handleSubmit}
    >
      <div className="rounded-3xl p-3 border border-slate-200/80 dark:border-slate-800/80 bg-white/75 dark:bg-slate-900/75 shadow-xl backdrop-blur-xl flex flex-col space-y-3 transition-colors duration-300">
        
        {(selectedSemester || selectedSubject) && (
          <div className="flex flex-wrap gap-2 px-1 items-center">
            {selectedSemester && (
              <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold tracking-wide border border-pink-200 dark:border-pink-900/50 bg-pink-50/50 dark:bg-pink-950/30 text-pink-600 dark:text-pink-400 backdrop-blur-sm select-none">
                <span>{selectedSemester.toUpperCase()}</span>
              </div>
            )}
            {selectedSubject && (
              <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold tracking-wide border border-violet-200 dark:border-violet-900/50 bg-violet-50/50 dark:bg-violet-950/30 text-violet-600 dark:text-violet-400 backdrop-blur-sm select-none">
                <span className="truncate">{selectedSubject}</span>
              </div>
            )}
          </div>
        )}

        <div className="flex items-end gap-2 bg-slate-50 dark:bg-slate-950 rounded-2xl p-2 border border-slate-200/50 dark:border-slate-800/50 focus-within:border-pink-400/70 transition-colors duration-200">
          <textarea
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={placeholder}
            disabled={disabled}
            rows={1}
            className="flex-1 max-h-32 min-h-[24px] bg-transparent resize-none border-0 focus:ring-0 outline-none text-sm sm:text-base px-2 py-1 text-slate-800 dark:text-slate-100 placeholder-slate-400 font-sans"
          />

          <button
            type="submit"
            disabled={disabled || !value.trim()}
            className="p-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-pink-500 text-white hover:opacity-95 shadow-md shadow-violet-500/20 transition-all active:scale-95 disabled:opacity-30 flex items-center justify-center min-w-[40px] min-h-[40px] group flex-shrink-0"
          >
            {disabled ? (
              <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : (
              <svg className="w-5 h-5 fill-current transform rotate-45 -translate-x-0.5 translate-y-0.5" viewBox="0 0 24 24">
                <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
              </svg>
            )}
          </button>
        </div>
      </div>
    </form>
  );
}