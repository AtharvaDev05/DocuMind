import { useState } from "react";
import { useNavigate } from "react-router-dom";

function formatFileSize(bytes) {
  if (!bytes || bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
}

function Sidebar({
  currentUser,
  conversations,
  activeConversationId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  onRenameConversation,
  documents,
  activeDocumentId,
  onSelectDocument,
  onDeleteDocument,
  onOpenUploadModal,
  theme,
  onToggleTheme,
}) {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState("chats");
  const [editingConvId, setEditingConvId] = useState(null);
  const [editTitle, setEditTitle] = useState("");

  const handleLogout = () => {
    localStorage.removeItem("access_token");
    navigate("/login");
  };

  const startEditing = (conv, e) => {
    e.stopPropagation();
    setEditingConvId(conv.id);
    setEditTitle(conv.title);
  };

  const handleRenameSubmit = (convId, e) => {
    e.preventDefault();
    if (editTitle.trim()) {
      onRenameConversation(convId, editTitle.trim());
    }
    setEditingConvId(null);
  };

  return (
    <aside className="hidden w-72 shrink-0 flex-col border-r border-slate-200/80 bg-white dark:border-slate-800 dark:bg-slate-900 lg:flex transition-colors duration-200">
      {/* Branding & Header */}
      <div className="border-b border-slate-100 dark:border-slate-800/80 p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500 shadow-md shadow-indigo-500/20">
              <span className="text-base font-bold text-white">✦</span>
            </div>
            <div className="min-w-0">
              <h1 className="text-base font-bold tracking-tight text-slate-900 dark:text-white leading-tight">
                DocuMind
              </h1>
              <p className="text-[11px] text-slate-400 dark:text-slate-500">AI PDF Intelligence</p>
            </div>
          </div>

          {/* Quick theme toggle */}
          <button
            onClick={onToggleTheme}
            className="flex h-7 w-7 items-center justify-center rounded-lg border border-slate-200 dark:border-slate-800 text-xs text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800 cursor-pointer transition"
            title={theme === "dark" ? "Light theme" : "Dark theme"}
          >
            {theme === "dark" ? "☀️" : "🌙"}
          </button>
        </div>

        {/* New Chat Button */}
        <button
          onClick={() => onNewConversation()}
          className="mt-3.5 flex w-full cursor-pointer items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-slate-900 to-indigo-950 dark:from-indigo-600 dark:to-purple-600 px-3.5 py-2.5 text-xs font-semibold text-white shadow-sm shadow-indigo-500/10 transition hover:opacity-95 active:scale-[0.98]"
        >
          <span className="text-sm leading-none font-bold">+</span>
          <span>New Chat</span>
        </button>
      </div>

      {/* Tabs Switcher: Chats vs Documents */}
      <div className="flex border-b border-slate-200/80 bg-slate-50/80 dark:border-slate-800 dark:bg-slate-950/40 p-1.5 text-xs">
        <button
          onClick={() => setActiveTab("chats")}
          className={`flex-1 cursor-pointer rounded-lg py-1.5 font-medium transition ${
            activeTab === "chats"
              ? "bg-white text-slate-900 shadow-xs dark:bg-slate-800 dark:text-white"
              : "text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
          }`}
        >
          Chats ({conversations.length})
        </button>
        <button
          onClick={() => setActiveTab("documents")}
          className={`flex-1 cursor-pointer rounded-lg py-1.5 font-medium transition ${
            activeTab === "documents"
              ? "bg-white text-slate-900 shadow-xs dark:bg-slate-800 dark:text-white"
              : "text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
          }`}
        >
          Documents ({documents.length})
        </button>
      </div>

      {/* Main List Area */}
      <div className="min-h-0 flex-1 overflow-y-auto px-3 py-3">
        {activeTab === "chats" ? (
          /* CONVERSATIONS LIST */
          <div className="space-y-1">
            {conversations.length === 0 ? (
              <div className="py-8 text-center text-xs text-slate-400 dark:text-slate-500">
                <p>No conversations yet.</p>
                <p className="mt-1 text-[11px]">Click "+ New Chat" to begin.</p>
              </div>
            ) : (
              conversations.map((conv) => {
                const isActive = conv.id === activeConversationId;
                const isEditing = conv.id === editingConvId;

                return (
                  <div
                    key={conv.id}
                    onClick={() => onSelectConversation(conv.id)}
                    className={`group relative flex cursor-pointer flex-col rounded-xl px-3 py-2.5 text-xs transition ${
                      isActive
                        ? "bg-indigo-50/90 text-indigo-950 font-medium dark:bg-indigo-950/60 dark:text-indigo-200 shadow-2xs"
                        : "text-slate-700 hover:bg-slate-100/80 dark:text-slate-300 dark:hover:bg-slate-800/60"
                    }`}
                  >
                    {isEditing ? (
                      <form
                        onSubmit={(e) => handleRenameSubmit(conv.id, e)}
                        className="flex items-center gap-1"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <input
                          type="text"
                          value={editTitle}
                          onChange={(e) => setEditTitle(e.target.value)}
                          autoFocus
                          onBlur={() => setEditingConvId(null)}
                          className="w-full rounded border border-indigo-400 bg-white dark:bg-slate-800 px-2 py-1 text-xs text-slate-900 dark:text-white outline-none"
                        />
                        <button
                          type="submit"
                          className="rounded bg-indigo-600 px-2 py-1 text-[10px] text-white hover:bg-indigo-700"
                        >
                          ✓
                        </button>
                      </form>
                    ) : (
                      <>
                        <div className="flex items-center justify-between gap-1">
                          <span className="truncate pr-1 font-medium">{conv.title}</span>

                          <div className="flex shrink-0 items-center gap-1 opacity-0 transition group-hover:opacity-100">
                            <button
                              onClick={(e) => startEditing(conv, e)}
                              title="Rename chat"
                              className="rounded p-1 text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700 hover:text-slate-700 dark:hover:text-slate-200"
                            >
                              ✎
                            </button>
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                if (confirm("Delete this conversation?")) {
                                  onDeleteConversation(conv.id);
                                }
                              }}
                              title="Delete chat"
                              className="rounded p-1 text-slate-400 hover:bg-red-100 dark:hover:bg-red-950 hover:text-red-600"
                            >
                              ✕
                            </button>
                          </div>
                        </div>

                        <div className="mt-1 flex items-center gap-1.5 text-[10px] text-slate-400 dark:text-slate-500">
                          {conv.document_name ? (
                            <span className="truncate rounded bg-slate-100 dark:bg-slate-800 px-1.5 py-0.5 text-slate-600 dark:text-slate-300">
                              📄 {conv.document_name}
                            </span>
                          ) : (
                            <span>All Documents</span>
                          )}
                          <span>•</span>
                          <span>{conv.message_count || 0} msgs</span>
                        </div>
                      </>
                    )}
                  </div>
                );
              })
            )}
          </div>
        ) : (
          /* DOCUMENTS LIBRARY LIST */
          <div className="space-y-2">
            <button
              onClick={onOpenUploadModal}
              className="flex w-full cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-slate-300 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-800/40 p-2.5 text-xs font-semibold text-slate-600 dark:text-slate-300 transition hover:border-indigo-400 hover:bg-indigo-50/40 hover:text-indigo-600 dark:hover:border-indigo-500"
            >
              <span>↑</span>
              <span>Upload New PDF</span>
            </button>

            {documents.length === 0 ? (
              <div className="py-8 text-center text-xs text-slate-400 dark:text-slate-500">
                <p>No documents uploaded.</p>
                <p className="mt-1 text-[11px]">Upload a PDF to begin chatting.</p>
              </div>
            ) : (
              documents.map((doc) => {
                const isSelected = doc.id === activeDocumentId;

                return (
                  <div
                    key={doc.id}
                    onClick={() => onSelectDocument(doc.id === activeDocumentId ? null : doc.id)}
                    className={`group relative flex cursor-pointer flex-col rounded-xl border p-2.5 text-xs transition ${
                      isSelected
                        ? "border-indigo-400 bg-indigo-50/70 shadow-xs dark:border-indigo-700 dark:bg-indigo-950/40"
                        : "border-slate-200/80 bg-white dark:border-slate-800 dark:bg-slate-850 hover:border-slate-300 dark:hover:border-slate-700"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <span className="text-base leading-none text-red-500">📄</span>
                        <div className="min-w-0">
                          <p className="truncate font-semibold text-slate-900 dark:text-white" title={doc.filename}>
                            {doc.filename}
                          </p>
                          <p className="text-[10px] text-slate-400 dark:text-slate-500">
                            {formatFileSize(doc.file_size)} • {doc.page_count || 1} pages
                          </p>
                        </div>
                      </div>

                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          if (confirm(`Delete "${doc.filename}"? This will remove its indexed embeddings.`)) {
                            onDeleteDocument(doc.id);
                          }
                        }}
                        title="Delete document"
                        className="rounded p-1 text-slate-400 opacity-0 transition hover:bg-red-100 dark:hover:bg-red-950 hover:text-red-600 group-hover:opacity-100"
                      >
                        ✕
                      </button>
                    </div>

                    <div className="mt-2.5 flex items-center justify-between">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium ${
                          isSelected
                            ? "bg-indigo-100 text-indigo-700 dark:bg-indigo-900/60 dark:text-indigo-300"
                            : "bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400"
                        }`}
                      >
                        <span
                          className={`h-1.5 w-1.5 rounded-full ${
                            isSelected ? "bg-indigo-600 dark:bg-indigo-400" : "bg-slate-400"
                          }`}
                        ></span>
                        {isSelected ? "Active Filter" : "Click to Scope"}
                      </span>

                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          onNewConversation(doc.id);
                        }}
                        className="rounded px-2 py-0.5 text-[10px] text-indigo-600 dark:text-indigo-400 transition hover:bg-indigo-50 dark:hover:bg-indigo-950 font-semibold"
                      >
                        Chat with this →
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        )}
      </div>

      {/* Bottom Section: User Account & Logout */}
      <div className="mt-auto border-t border-slate-200/80 dark:border-slate-800 p-3.5">
        <div className="flex items-center gap-3 rounded-xl px-2 py-1.5">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center overflow-hidden rounded-full bg-gradient-to-tr from-indigo-500 to-purple-600 text-xs font-bold text-white shadow-xs">
            {currentUser?.profile_picture ? (
              <img
                src={currentUser.profile_picture}
                alt="Profile"
                className="h-full w-full object-cover"
                referrerPolicy="no-referrer"
              />
            ) : (
              currentUser?.username?.charAt(0).toUpperCase() || "U"
            )}
          </div>

          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-semibold text-slate-900 dark:text-white">
              {currentUser?.username || "DocuMind User"}
            </p>
            <p className="truncate text-[10px] text-slate-400 dark:text-slate-500">
              {currentUser?.email || "Account"}
            </p>
          </div>

          <button
            onClick={handleLogout}
            title="Log out"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 dark:hover:bg-red-950/60 hover:text-red-600 transition cursor-pointer"
          >
            ↪
          </button>
        </div>
      </div>
    </aside>
  );
}

export default Sidebar;
