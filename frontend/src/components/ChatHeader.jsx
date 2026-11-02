import { useState } from "react";

function ChatHeader({
  activeConversation,
  documents,
  activeDocumentId,
  onSelectDocument,
  onOpenUploadModal,
  onSummarizeDocument,
  onExportChat,
  searchQuery,
  onSearchChange,
  theme,
  onToggleTheme,
}) {
  const [showDocDropdown, setShowDocDropdown] = useState(false);
  const [showSearch, setShowSearch] = useState(false);

  const activeDoc = documents.find((d) => d.id === activeDocumentId);

  return (
    <header className="shrink-0 border-b border-slate-200/80 bg-white/90 px-4 py-3 backdrop-blur-md dark:border-slate-800/90 dark:bg-slate-900/90 transition-colors">
      <div className="mx-auto flex max-w-5xl items-center justify-between gap-3">
        {/* Left: Conversation Title & Document Context */}
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <h2 className="truncate text-sm font-bold tracking-tight text-slate-900 dark:text-white sm:text-base">
              {activeConversation?.title || "New Conversation"}
            </h2>
            {activeDoc && (
              <span className="hidden sm:inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-800 dark:bg-emerald-950/80 dark:text-emerald-300">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
                Active
              </span>
            )}
          </div>
          <p className="truncate text-[11px] text-slate-500 dark:text-slate-400">
            {activeDoc
              ? `Scoped to ${activeDoc.filename} (${activeDoc.page_count || 1} pages)`
              : "Searching across all library documents"}
          </p>
        </div>

        {/* Right: Actions, Filters, Theme Switcher */}
        <div className="flex items-center gap-1.5 sm:gap-2">
          {/* In-Chat Search Bar */}
          {showSearch ? (
            <div className="flex items-center rounded-xl border border-indigo-300 bg-white px-2 py-1 dark:border-indigo-500/50 dark:bg-slate-800 shadow-xs">
              <span className="text-xs text-slate-400">🔍</span>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => onSearchChange(e.target.value)}
                placeholder="Search in chat..."
                autoFocus
                className="w-28 sm:w-36 bg-transparent px-1.5 text-xs text-slate-900 dark:text-white outline-none placeholder:text-slate-400"
              />
              <button
                onClick={() => {
                  onSearchChange("");
                  setShowSearch(false);
                }}
                className="text-xs text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer"
              >
                ✕
              </button>
            </div>
          ) : (
            <button
              onClick={() => setShowSearch(true)}
              className="flex h-8 w-8 cursor-pointer items-center justify-center rounded-xl border border-slate-200 bg-white text-xs text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700 transition"
              title="Search conversation"
            >
              🔍
            </button>
          )}

          {/* Summarize Document Button (Active when a doc is selected) */}
          {activeDoc && (
            <button
              onClick={() => onSummarizeDocument(activeDoc.id)}
              className="hidden md:flex cursor-pointer items-center gap-1.5 rounded-xl border border-purple-200 bg-purple-50/70 px-2.5 py-1.5 text-xs font-semibold text-purple-700 hover:bg-purple-100 dark:border-purple-900/60 dark:bg-purple-950/40 dark:text-purple-300 dark:hover:bg-purple-900/60 transition"
              title="Generate Executive Document Summary"
            >
              <span>⚡</span>
              <span>Summarize</span>
            </button>
          )}

          {/* Export Chat Button */}
          {activeConversation?.messages?.length > 0 && (
            <button
              onClick={onExportChat}
              className="flex h-8 w-8 cursor-pointer items-center justify-center rounded-xl border border-slate-200 bg-white text-xs text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700 transition"
              title="Export Chat as Text file"
            >
              📥
            </button>
          )}

          {/* Document Scope Dropdown */}
          <div className="relative">
            <button
              onClick={() => setShowDocDropdown((prev) => !prev)}
              className={`flex items-center gap-1.5 rounded-xl border px-2.5 py-1.5 text-xs font-medium transition cursor-pointer ${
                activeDoc
                  ? "border-indigo-300 bg-indigo-50/80 text-indigo-900 dark:border-indigo-700/60 dark:bg-indigo-950/50 dark:text-indigo-200"
                  : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-800/80 dark:text-slate-300 dark:hover:bg-slate-800"
              }`}
            >
              <span>{activeDoc ? "📄" : "📚"}</span>
              <span className="max-w-[100px] truncate sm:max-w-[150px]">
                {activeDoc ? activeDoc.filename : "All Docs"}
              </span>
              <span className="text-[10px] text-slate-400">▾</span>
            </button>

            {showDocDropdown && (
              <div
                className="absolute right-0 top-full z-30 mt-1.5 w-64 rounded-xl border border-slate-200 bg-white p-1.5 shadow-xl dark:border-slate-800 dark:bg-slate-900"
                onMouseLeave={() => setShowDocDropdown(false)}
              >
                <div className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                  Target Search Scope
                </div>
                <button
                  onClick={() => {
                    onSelectDocument(null);
                    setShowDocDropdown(false);
                  }}
                  className={`flex w-full cursor-pointer items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs text-left transition ${
                    !activeDocumentId
                      ? "bg-indigo-50 text-indigo-700 font-semibold dark:bg-indigo-950/80 dark:text-indigo-300"
                      : "text-slate-700 hover:bg-slate-50 dark:text-slate-300 dark:hover:bg-slate-800"
                  }`}
                >
                  <span>📚</span>
                  <span>All Uploaded Documents</span>
                </button>

                <div className="my-1 border-t border-slate-100 dark:border-slate-800"></div>

                <div className="max-h-48 overflow-y-auto space-y-0.5">
                  {documents.length === 0 ? (
                    <div className="p-2 text-center text-[11px] text-slate-400">
                      No documents uploaded yet
                    </div>
                  ) : (
                    documents.map((doc) => (
                      <button
                        key={doc.id}
                        onClick={() => {
                          onSelectDocument(doc.id);
                          setShowDocDropdown(false);
                        }}
                        className={`flex w-full cursor-pointer items-center justify-between rounded-lg px-2.5 py-1.5 text-xs text-left transition ${
                          doc.id === activeDocumentId
                            ? "bg-indigo-50 text-indigo-700 font-semibold dark:bg-indigo-950/80 dark:text-indigo-300"
                            : "text-slate-700 hover:bg-slate-50 dark:text-slate-300 dark:hover:bg-slate-800"
                        }`}
                      >
                        <span className="truncate pr-1">📄 {doc.filename}</span>
                        <span className="text-[10px] text-slate-400 shrink-0">
                          {doc.page_count || 1}p
                        </span>
                      </button>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Upload Button */}
          <button
            onClick={onOpenUploadModal}
            className="flex cursor-pointer items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 shadow-2xs hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700 transition"
            title="Upload PDF"
          >
            <span>↑</span>
            <span className="hidden sm:inline">Upload</span>
          </button>

          {/* Theme Toggle Button (Light / Dark) */}
          <button
            onClick={onToggleTheme}
            className="flex h-8 w-8 cursor-pointer items-center justify-center rounded-xl border border-slate-200 bg-white text-xs hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-800 dark:hover:bg-slate-700 transition"
            title={theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"}
            aria-label="Toggle color theme"
          >
            {theme === "dark" ? "☀️" : "🌙"}
          </button>
        </div>
      </div>
    </header>
  );
}

export default ChatHeader;
