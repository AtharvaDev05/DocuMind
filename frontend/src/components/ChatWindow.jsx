import { useEffect, useRef, useState } from "react";
import ChatMessage from "./ChatMessage";
import ChatPlaceholder from "./ChatPlaceholder";

function ChatWindow({
  messages,
  loading,
  hasDocuments,
  activeDocument,
  suggestedQuestions,
  onSelectQuestion,
  onOpenUploadModal,
  onSummarizeDocument,
  onRegenerate,
  searchQuery = "",
}) {
  const chatContainerRef = useRef(null);
  const bottomRef = useRef(null);
  const [showScrollButton, setShowScrollButton] = useState(false);

  const checkScrollPosition = () => {
    const container = chatContainerRef.current;
    if (!container) return;
    const distanceFromBottom =
      container.scrollHeight - container.scrollTop - container.clientHeight;
    setShowScrollButton(distanceFromBottom > 150);
  };

  useEffect(() => {
    const container = chatContainerRef.current;
    if (!container) return;
    container.addEventListener("scroll", checkScrollPosition);
    return () => container.removeEventListener("scroll", checkScrollPosition);
  }, []);

  useEffect(() => {
    const container = chatContainerRef.current;
    if (!container) return;
    const distanceFromBottom =
      container.scrollHeight - container.scrollTop - container.clientHeight;
    if (distanceFromBottom <= 200) {
      bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, loading]);

  const scrollToBottom = () => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  // Filter messages if search query is active
  const filteredMessages = searchQuery.trim()
    ? messages.filter((m) =>
        m.content.toLowerCase().includes(searchQuery.toLowerCase().trim())
      )
    : messages;

  return (
    <div
      ref={chatContainerRef}
      className="relative min-h-0 flex-1 overflow-y-auto px-4 py-6 sm:px-6 bg-slate-100/60 dark:bg-slate-950 transition-colors"
    >
      <div className="mx-auto flex max-w-3xl flex-col gap-4">
        {messages.length === 0 && !loading ? (
          <ChatPlaceholder
            hasDocuments={hasDocuments}
            activeDocument={activeDocument}
            suggestedQuestions={suggestedQuestions}
            onSelectQuestion={onSelectQuestion}
            onOpenUploadModal={onOpenUploadModal}
            onSummarizeDocument={onSummarizeDocument}
          />
        ) : (
          <>
            {searchQuery && (
              <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-2 text-center text-xs text-indigo-700 dark:border-indigo-900/60 dark:bg-indigo-950/40 dark:text-indigo-300">
                Found {filteredMessages.length} message(s) matching "{searchQuery}"
              </div>
            )}

            {filteredMessages.map((message, index) => {
              const isLastAssistant =
                message.role === "assistant" && index === messages.length - 1;
              return (
                <ChatMessage
                  key={message.id || index}
                  message={message}
                  onRegenerate={isLastAssistant ? onRegenerate : undefined}
                  isLastAssistant={isLastAssistant}
                />
              );
            })}

            {loading && (
              <div className="flex justify-start animate-fadeIn">
                <div className="rounded-2xl border border-slate-200/80 bg-white px-4 py-3 shadow-2xs dark:border-slate-800 dark:bg-slate-900">
                  <div className="flex items-center gap-1.5">
                    <span className="h-2 w-2 animate-bounce rounded-full bg-indigo-500"></span>
                    <span className="h-2 w-2 animate-bounce rounded-full bg-purple-500 [animation-delay:150ms]"></span>
                    <span className="h-2 w-2 animate-bounce rounded-full bg-pink-500 [animation-delay:300ms]"></span>
                  </div>
                </div>
              </div>
            )}

            <div ref={bottomRef}></div>
          </>
        )}
      </div>

      {showScrollButton && (
        <button
          onClick={scrollToBottom}
          className="sticky bottom-4 left-1/2 z-10 flex h-9 w-9 -translate-x-1/2 cursor-pointer items-center justify-center rounded-full border border-slate-200 bg-white text-slate-600 shadow-md transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
          aria-label="Scroll to bottom"
          title="Scroll to latest message"
        >
          ↓
        </button>
      )}
    </div>
  );
}

export default ChatWindow;
