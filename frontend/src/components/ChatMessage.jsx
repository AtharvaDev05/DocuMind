import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

function ChatMessage({ message, onRegenerate, isLastAssistant }) {
  const isUser = message.role === "user";
  const [showSources, setShowSources] = useState(false);
  const [copied, setCopied] = useState(false);
  const [feedback, setFeedback] = useState(null); // 'like' | 'dislike' | null

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className={`flex w-full ${isUser ? "justify-end" : "justify-start"} animate-fadeIn`}>
      <div className="max-w-[92%] sm:max-w-[85%]">
        {/* Message Header Label */}
        <div
          className={`mb-1.5 flex items-center gap-2 text-[11px] font-medium sm:text-xs ${
            isUser
              ? "justify-end text-slate-500 dark:text-slate-400"
              : "justify-start text-indigo-600 dark:text-indigo-400 font-semibold"
          }`}
        >
          {!isUser && (
            <span className="flex h-4 w-4 items-center justify-center rounded-md bg-indigo-100 dark:bg-indigo-950/70 text-indigo-600 dark:text-indigo-400 text-[10px]">
              ✦
            </span>
          )}
          <span>{isUser ? "You" : "DocuMind Assistant"}</span>
        </div>

        {/* Message Bubble Card */}
        <div
          className={`group relative rounded-2xl px-4 py-3.5 shadow-sm transition-all duration-150 ${
            isUser
              ? "rounded-tr-xs bg-gradient-to-r from-slate-900 to-indigo-950 text-white dark:from-indigo-600 dark:to-purple-700 shadow-indigo-500/10"
              : "rounded-tl-xs border border-slate-200/80 bg-white text-slate-800 dark:border-slate-800 dark:bg-slate-900/90 dark:text-slate-100 shadow-slate-200/50 dark:shadow-none"
          }`}
        >
          {/* Markdown Content */}
          <div
            className={`prose prose-xs sm:prose-sm max-w-none break-words leading-relaxed ${
              isUser
                ? "prose-invert"
                : "dark:prose-invert prose-headings:font-bold prose-a:text-indigo-600 dark:prose-a:text-indigo-400 prose-table:border-collapse prose-th:border prose-th:border-slate-300 dark:prose-th:border-slate-700 prose-th:bg-slate-100 dark:prose-th:bg-slate-800/80 prose-th:p-2 prose-td:border prose-td:border-slate-300 dark:prose-td:border-slate-700 prose-td:p-2 prose-pre:bg-slate-900 prose-pre:text-slate-100"
            }`}
          >
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          </div>

          {/* Quick Action Toolbar (Copy, Feedback, Regenerate) */}
          <div
            className={`mt-2 flex items-center gap-1 text-[11px] opacity-80 sm:opacity-0 sm:group-hover:opacity-100 transition-opacity ${
              isUser ? "justify-end text-slate-300" : "justify-end text-slate-400 dark:text-slate-500"
            }`}
          >
            <button
              onClick={handleCopy}
              className="flex items-center gap-1 rounded-md px-1.5 py-0.5 hover:bg-black/10 dark:hover:bg-white/10 transition cursor-pointer"
              title="Copy message"
            >
              <span>{copied ? "✓" : "📋"}</span>
              <span className="text-[10px]">{copied ? "Copied" : "Copy"}</span>
            </button>

            {!isUser && (
              <>
                <button
                  onClick={() => setFeedback(feedback === "like" ? null : "like")}
                  className={`rounded-md p-1 hover:bg-black/5 dark:hover:bg-white/10 transition cursor-pointer ${
                    feedback === "like" ? "text-green-600 dark:text-green-400 font-bold" : ""
                  }`}
                  title="Helpful"
                >
                  👍
                </button>
                <button
                  onClick={() => setFeedback(feedback === "dislike" ? null : "dislike")}
                  className={`rounded-md p-1 hover:bg-black/5 dark:hover:bg-white/10 transition cursor-pointer ${
                    feedback === "dislike" ? "text-red-500 font-bold" : ""
                  }`}
                  title="Not helpful"
                >
                  👎
                </button>

                {isLastAssistant && onRegenerate && (
                  <button
                    onClick={onRegenerate}
                    className="flex items-center gap-1 rounded-md px-1.5 py-0.5 hover:bg-black/5 dark:hover:bg-white/10 transition cursor-pointer text-indigo-600 dark:text-indigo-400 font-medium"
                    title="Regenerate response"
                  >
                    <span>↻</span>
                    <span className="text-[10px]">Retry</span>
                  </button>
                )}
              </>
            )}
          </div>

          {/* Verified Citations Drawer */}
          {message.role === "assistant" && message.sources?.length > 0 && (
            <div className="mt-3 border-t border-slate-100 dark:border-slate-800/80 pt-2.5">
              <button
                onClick={() => setShowSources((prev) => !prev)}
                className="flex w-full cursor-pointer items-center justify-between text-left text-[11px] font-semibold text-indigo-600 dark:text-indigo-400 hover:text-indigo-700 dark:hover:text-indigo-300 transition sm:text-xs"
              >
                <span className="flex items-center gap-1.5">
                  <span>📚</span>
                  <span>Verified Citations ({message.sources.length})</span>
                </span>
                <span className="text-xs font-bold">{showSources ? "⌃" : "⌄"}</span>
              </button>

              {showSources && (
                <div className="mt-2.5 space-y-2">
                  {message.sources.map((source, index) => {
                    const isObject = typeof source === "object" && source !== null;
                    const filename = isObject ? source.filename || "Document.pdf" : "Document.pdf";
                    const pageNumber = isObject ? source.page_number : null;
                    const excerpt = isObject ? source.excerpt : source;

                    return (
                      <div
                        key={index}
                        className="rounded-xl border border-slate-100 dark:border-slate-800 bg-slate-50/80 dark:bg-slate-950/60 p-2.5 text-[11px] text-slate-600 dark:text-slate-300 sm:text-xs shadow-2xs"
                      >
                        <div className="flex items-center justify-between gap-2 pb-1 border-b border-slate-200/50 dark:border-slate-800/70 font-medium">
                          <span className="truncate text-slate-800 dark:text-slate-200 font-semibold">
                            📄 {filename}
                          </span>
                          {pageNumber && (
                            <span className="shrink-0 rounded-md bg-indigo-100 dark:bg-indigo-950/80 px-2 py-0.5 text-[10px] font-bold text-indigo-700 dark:text-indigo-300">
                              Page {pageNumber}
                            </span>
                          )}
                        </div>
                        <p className="mt-1.5 italic text-slate-600 dark:text-slate-400 leading-relaxed font-sans">
                          "{excerpt}"
                        </p>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default ChatMessage;
