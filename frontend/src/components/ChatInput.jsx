import { useState } from "react";

function ChatInput({
  onSend,
  loading,
  hasDocuments,
  activeDocument,
  onOpenUploadModal,
}) {
  const [input, setInput] = useState("");

  const handleSubmit = () => {
    if (!input.trim() || loading) return;
    onSend(input.trim());
    setInput("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="shrink-0 border-t border-slate-200/80 bg-white/90 px-4 py-3 backdrop-blur-md dark:border-slate-800 dark:bg-slate-900/90 sm:px-6 transition-colors">
      <div className="mx-auto max-w-3xl">
        {!hasDocuments ? (
          /* Empty library state */
          <div className="rounded-2xl border border-dashed border-slate-300 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800/40 p-3.5 text-center">
            <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
              No documents found in your library.
            </p>
            <button
              onClick={onOpenUploadModal}
              className="mt-2 inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-gradient-to-r from-slate-900 to-indigo-950 dark:from-indigo-600 dark:to-purple-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm hover:opacity-95 transition"
            >
              <span>↑</span>
              <span>Upload PDF to Start</span>
            </button>
          </div>
        ) : (
          /* Active Chat Input Area */
          <>
            <div className="rounded-2xl border border-slate-300 dark:border-slate-700/80 bg-slate-50/70 dark:bg-slate-800/60 p-2 shadow-2xs transition focus-within:border-indigo-500 focus-within:ring-2 focus-within:ring-indigo-500/20 focus-within:bg-white dark:focus-within:bg-slate-850">
              <div className="flex items-end gap-2">
                <textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder={
                    activeDocument
                      ? `Ask anything about "${activeDocument.filename}"...`
                      : "Ask questions across your entire document library..."
                  }
                  disabled={loading}
                  rows={1}
                  className="max-h-32 min-h-11 min-w-0 flex-1 resize-none overflow-y-auto bg-transparent px-3 py-2.5 text-xs sm:text-sm text-slate-900 dark:text-white outline-none placeholder:text-slate-400 dark:placeholder:text-slate-500 disabled:cursor-not-allowed disabled:opacity-60"
                />

                <button
                  onClick={handleSubmit}
                  disabled={loading || !input.trim()}
                  className="flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-xl bg-gradient-to-r from-slate-900 to-indigo-950 dark:from-indigo-600 dark:to-purple-600 text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40 shadow-xs"
                  aria-label="Send message"
                  title="Send message (Enter)"
                >
                  {loading ? (
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-slate-400 border-t-white"></span>
                  ) : (
                    <span className="text-base leading-none">➤</span>
                  )}
                </button>
              </div>
            </div>

            <div className="mt-2 flex items-center justify-between px-1 text-[11px] text-slate-400 dark:text-slate-500">
              <span>Enter to send · Shift + Enter for new line</span>
              <span className="truncate max-w-[200px]">
                {activeDocument ? `Target: ${activeDocument.filename}` : "Target: All Library"}
              </span>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

export default ChatInput;
