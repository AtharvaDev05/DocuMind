function ChatPlaceholder({
  hasDocuments,
  activeDocument,
  suggestedQuestions = [],
  onSelectQuestion,
  onOpenUploadModal,
  onSummarizeDocument,
}) {
  return (
    <div className="flex h-full items-center justify-center px-4 py-8 sm:px-6">
      <div className="w-full max-w-xl text-center animate-fadeIn">
        {/* Glow Logo */}
        <div className="relative mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-tr from-indigo-500 via-purple-500 to-pink-500 p-0.5 shadow-xl shadow-indigo-500/20">
          <div className="flex h-full w-full items-center justify-center rounded-[14px] bg-white dark:bg-slate-900 transition-colors">
            <span className="text-2xl font-bold bg-gradient-to-r from-indigo-500 to-purple-600 bg-clip-text text-transparent">
              ✦
            </span>
          </div>
        </div>

        <h2 className="mt-5 text-xl font-extrabold tracking-tight text-slate-900 dark:text-white sm:text-2xl">
          DocuMind Intelligence
        </h2>

        <p className="mt-2 text-xs sm:text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto leading-relaxed">
          Ask questions, explore executive summaries, and verify exact page citations grounded in your documents.
        </p>

        {!hasDocuments ? (
          <div className="mt-6 flex flex-col items-center">
            <button
              onClick={onOpenUploadModal}
              className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-gradient-to-r from-slate-900 to-indigo-950 dark:from-indigo-600 dark:to-purple-600 px-4 py-2.5 text-xs font-semibold text-white shadow-md shadow-indigo-500/20 hover:opacity-95 transition active:scale-95"
            >
              <span>↑</span>
              <span>Upload Your First PDF</span>
            </button>
            <p className="mt-2 text-[11px] text-slate-400">PDFs are processed and indexed with hybrid search.</p>
          </div>
        ) : (
          <div className="mt-7 space-y-4">
            {/* Quick Actions & Suggested Questions Header */}
            <div className="flex items-center justify-between px-1">
              <span className="text-xs font-bold text-slate-700 dark:text-slate-300">
                {activeDocument ? `Suggested Questions for ${activeDocument.filename}` : "Suggested Exploration"}
              </span>

              {activeDocument && (
                <button
                  onClick={() => onSummarizeDocument(activeDocument.id)}
                  className="inline-flex items-center gap-1 text-[11px] font-semibold text-purple-600 dark:text-purple-400 hover:underline cursor-pointer"
                >
                  <span>⚡</span>
                  <span>Summarize Document</span>
                </button>
              )}
            </div>

            {/* Questions Grid */}
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 text-left">
              {(suggestedQuestions.length > 0 ? suggestedQuestions : [
                "What are the main takeaways from this document?",
                "Can you outline the methodology or procedures?",
                "What important dates, parties, or figures are mentioned?",
                "What are the primary conclusions or next steps?"
              ]).map((q, idx) => (
                <button
                  key={idx}
                  onClick={() => onSelectQuestion(q)}
                  className="group flex flex-col justify-between rounded-xl border border-slate-200/80 bg-white/80 p-3 text-xs text-slate-700 shadow-2xs hover:border-indigo-400 hover:bg-indigo-50/40 dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-200 dark:hover:border-indigo-600/70 dark:hover:bg-indigo-950/30 transition text-left cursor-pointer"
                >
                  <span className="line-clamp-2 font-medium">{q}</span>
                  <span className="mt-2 text-[10px] font-bold text-indigo-500 dark:text-indigo-400 opacity-0 group-hover:opacity-100 transition-opacity">
                    Ask question →
                  </span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default ChatPlaceholder;
