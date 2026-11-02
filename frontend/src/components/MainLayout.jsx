import { useState, useEffect, useCallback } from "react";
import Sidebar from "./Sidebar";
import ChatHeader from "./ChatHeader";
import ChatWindow from "./ChatWindow";
import ChatInput from "./ChatInput";
import UploadArea from "./UploadArea";
import {
  getCurrentUser,
  fetchDocuments,
  deleteDocument,
  fetchConversations,
  fetchConversation,
  createConversation,
  updateConversation,
  deleteConversation,
  sendQueryStream,
  sendQuery,
  fetchSuggestedQuestions,
  summarizeDocument,
} from "../utils/api";

function MainLayout() {
  const [currentUser, setCurrentUser] = useState(null);
  const [conversations, setConversations] = useState([]);
  const [activeConversation, setActiveConversation] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [activeDocumentId, setActiveDocumentId] = useState(null);
  const [suggestedQuestions, setSuggestedQuestions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  // Theme Management (Light / Dark)
  const [theme, setTheme] = useState(() => {
    const saved = localStorage.getItem("theme");
    if (saved) return saved;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  });

  useEffect(() => {
    if (theme === "dark") {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }
    localStorage.setItem("theme", theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  };

  // Initial Data Fetching
  useEffect(() => {
    let isMounted = true;

    async function initializeApp() {
      try {
        const user = await getCurrentUser();
        if (!isMounted) return;
        setCurrentUser(user);

        if (user) {
          const [docsData, convsData] = await Promise.all([
            fetchDocuments().catch(() => []),
            fetchConversations().catch(() => []),
          ]);

          if (!isMounted) return;

          setDocuments(docsData);
          setConversations(convsData);

          if (convsData.length > 0) {
            const activeDetail = await fetchConversation(convsData[0].id).catch(() => null);
            if (activeDetail && isMounted) {
              setActiveConversation(activeDetail);
              setActiveDocumentId(activeDetail.document_id || null);
            }
          }
        }
      } catch (err) {
        console.error("Initialization error:", err);
      }
    }

    initializeApp();

    return () => {
      isMounted = false;
    };
  }, []);

  // Fetch suggested questions whenever active document changes
  useEffect(() => {
    if (activeDocumentId) {
      fetchSuggestedQuestions(activeDocumentId)
        .then((questions) => {
          if (Array.isArray(questions) && questions.length > 0) {
            setSuggestedQuestions(questions);
          }
        })
        .catch(() => setSuggestedQuestions([]));
    } else {
      setSuggestedQuestions([]);
    }
  }, [activeDocumentId]);

  // Switch Conversation
  const handleSelectConversation = async (convId) => {
    if (activeConversation?.id === convId) return;

    try {
      const detail = await fetchConversation(convId);
      setActiveConversation(detail);
      setActiveDocumentId(detail.document_id || null);
      setSearchQuery("");
    } catch (err) {
      console.error("Failed to load conversation:", err);
    }
  };

  // Create New Conversation
  const handleNewConversation = async (documentId = null) => {
    try {
      const doc = documents.find((d) => d.id === documentId);
      const title = doc ? `Chat with ${doc.filename}` : "New Conversation";
      const newConv = await createConversation(title, documentId);

      setConversations((prev) => [newConv, ...prev]);
      setActiveConversation({
        ...newConv,
        messages: [],
      });
      setActiveDocumentId(documentId);
      setSearchQuery("");
    } catch (err) {
      console.error("Failed to create conversation:", err);
    }
  };

  // Rename Conversation
  const handleRenameConversation = async (convId, newTitle) => {
    try {
      const updated = await updateConversation(convId, { title: newTitle });
      setConversations((prev) =>
        prev.map((c) => (c.id === convId ? { ...c, title: updated.title } : c))
      );
      if (activeConversation?.id === convId) {
        setActiveConversation((prev) => ({ ...prev, title: updated.title }));
      }
    } catch (err) {
      console.error("Failed to rename conversation:", err);
    }
  };

  // Delete Conversation
  const handleDeleteConversation = async (convId) => {
    try {
      await deleteConversation(convId);
      const remaining = conversations.filter((c) => c.id !== convId);
      setConversations(remaining);

      if (activeConversation?.id === convId) {
        if (remaining.length > 0) {
          const nextDetail = await fetchConversation(remaining[0].id);
          setActiveConversation(nextDetail);
          setActiveDocumentId(nextDetail.document_id || null);
        } else {
          setActiveConversation(null);
          setActiveDocumentId(null);
        }
      }
    } catch (err) {
      console.error("Failed to delete conversation:", err);
    }
  };

  // Select / Filter Document
  const handleSelectDocument = async (docId) => {
    setActiveDocumentId(docId);

    if (activeConversation) {
      try {
        await updateConversation(activeConversation.id, { document_id: docId });
        setActiveConversation((prev) => ({
          ...prev,
          document_id: docId,
          document: documents.find((d) => d.id === docId) || null,
        }));
        setConversations((prev) =>
          prev.map((c) =>
            c.id === activeConversation.id
              ? {
                  ...c,
                  document_id: docId,
                  document_name: documents.find((d) => d.id === docId)?.filename || null,
                }
              : c
          )
        );
      } catch (err) {
        console.error("Failed to update conversation document scope:", err);
      }
    }
  };

  // Delete Document
  const handleDeleteDocument = async (docId) => {
    try {
      await deleteDocument(docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));

      if (activeDocumentId === docId) {
        setActiveDocumentId(null);
      }

      const freshConvs = await fetchConversations().catch(() => []);
      setConversations(freshConvs);

      if (activeConversation?.document_id === docId) {
        setActiveConversation((prev) => ({
          ...prev,
          document_id: null,
          document: null,
        }));
      }
    } catch (err) {
      console.error("Failed to delete document:", err);
    }
  };

  // Upload PDF Handler
  const handleUploadSuccess = (newDoc) => {
    setDocuments((prev) => [newDoc, ...prev]);
    setActiveDocumentId(newDoc.id);

    if (activeConversation && !activeConversation.document_id) {
      handleSelectDocument(newDoc.id);
    } else if (!activeConversation) {
      handleNewConversation(newDoc.id);
    }
  };

  // Summarize Document Action
  const handleSummarizeDocument = async (docId) => {
    const doc = documents.find((d) => d.id === docId);
    if (!doc) return;

    await handleSend(`Please provide a comprehensive summary and key takeaways of ${doc.filename}.`);
  };

  // Export Chat to Text File
  const handleExportChat = () => {
    if (!activeConversation || !activeConversation.messages?.length) return;

    let content = `# ${activeConversation.title}\n`;
    content += `Exported on: ${new Date().toLocaleString()}\n`;
    if (activeDoc) content += `Document: ${activeDoc.filename}\n`;
    content += `\n${"=".repeat(60)}\n\n`;

    for (const msg of activeConversation.messages) {
      const sender = msg.role === "user" ? "USER" : "DOCUMIND ASSISTANT";
      content += `[${sender}]:\n${msg.content}\n\n`;
      if (msg.sources && msg.sources.length > 0) {
        content += `Sources:\n`;
        for (const s of msg.sources) {
          if (typeof s === "object") {
            content += `- Page ${s.page_number} (${s.filename}): "${s.excerpt}"\n`;
          } else {
            content += `- ${s}\n`;
          }
        }
        content += "\n";
      }
      content += `${"-".repeat(40)}\n\n`;
    }

    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${activeConversation.title.replace(/[^a-zA-Z0-9_-]/g, "_")}.txt`;
    link.click();
    URL.revokeObjectURL(url);
  };

  // Regenerate Last Answer
  const handleRegenerate = async () => {
    if (!activeConversation?.messages?.length) return;
    const msgs = activeConversation.messages;

    let lastUserQuestion = null;
    for (let i = msgs.length - 1; i >= 0; i--) {
      if (msgs[i].role === "user") {
        lastUserQuestion = msgs[i].content;
        break;
      }
    }

    if (lastUserQuestion) {
      // Remove last assistant message
      setActiveConversation((prev) => ({
        ...prev,
        messages: prev.messages.filter((_, idx) => idx !== prev.messages.length - 1),
      }));
      await handleSend(lastUserQuestion);
    }
  };

  // Send Message with Streaming (Typewriter Effect)
  const handleSend = async (question) => {
    let currentConvId = activeConversation?.id;

    if (!currentConvId) {
      try {
        const newConv = await createConversation(
          question.slice(0, 45),
          activeDocumentId
        );
        currentConvId = newConv.id;
        setActiveConversation({
          ...newConv,
          messages: [],
        });
        setConversations((prev) => [newConv, ...prev]);
      } catch (err) {
        console.error("Failed to create conversation:", err);
      }
    }

    const tempUserMsgId = Date.now();
    const tempAssistantMsgId = tempUserMsgId + 1;

    const optimisticUserMsg = {
      id: tempUserMsgId,
      role: "user",
      content: question,
      created_at: new Date().toISOString(),
    };

    const initialAssistantMsg = {
      id: tempAssistantMsgId,
      role: "assistant",
      content: "",
      sources: [],
      created_at: new Date().toISOString(),
    };

    setActiveConversation((prev) => ({
      ...prev,
      messages: [...(prev?.messages || []), optimisticUserMsg, initialAssistantMsg],
    }));

    setLoading(true);

    try {
      await sendQueryStream({
        question,
        conversationId: currentConvId,
        documentId: activeDocumentId,
        onMetadata: (metadata) => {
          if (metadata.conversation_id && !currentConvId) {
            currentConvId = metadata.conversation_id;
          }
          setActiveConversation((prev) => {
            const msgs = [...(prev?.messages || [])];
            const targetMsg = msgs.find((m) => m.id === tempAssistantMsgId);
            if (targetMsg) {
              targetMsg.sources = metadata.sources || [];
            }
            return {
              ...prev,
              id: metadata.conversation_id || prev.id,
              messages: msgs,
            };
          });
        },
        onToken: (token) => {
          setActiveConversation((prev) => {
            const msgs = [...(prev?.messages || [])];
            const targetMsg = msgs.find((m) => m.id === tempAssistantMsgId);
            if (targetMsg) {
              targetMsg.content += token;
            }
            return { ...prev, messages: msgs };
          });
        },
        onDone: (data) => {
          setLoading(false);
          if (data.message_id) {
            setActiveConversation((prev) => {
              const msgs = [...(prev?.messages || [])];
              const targetMsg = msgs.find((m) => m.id === tempAssistantMsgId);
              if (targetMsg) {
                targetMsg.id = data.message_id;
              }
              return { ...prev, messages: msgs };
            });
          }
          fetchConversations().then(setConversations).catch(() => {});
        },
        onError: (err) => {
          console.error("Stream error, falling back:", err);
          setActiveConversation((prev) => {
            const msgs = [...(prev?.messages || [])];
            const targetMsg = msgs.find((m) => m.id === tempAssistantMsgId);
            if (targetMsg) {
              targetMsg.content = `⚠️ ${err.message || "Something went wrong while generating the answer."}`;
            }
            return { ...prev, messages: msgs };
          });
          setLoading(false);
        },
      });
    } catch (error) {
      console.error("Query stream error:", error);
      setLoading(false);
    }
  };

  const activeDoc = documents.find((d) => d.id === activeDocumentId);
  const currentMessages = activeConversation?.messages || [];

  return (
    <main className="flex h-screen overflow-hidden bg-slate-100 dark:bg-slate-950 transition-colors duration-200">
      {/* Sidebar with Chats, Document Library, and Theme Controls */}
      <Sidebar
        currentUser={currentUser}
        conversations={conversations}
        activeConversationId={activeConversation?.id}
        onSelectConversation={handleSelectConversation}
        onNewConversation={handleNewConversation}
        onDeleteConversation={handleDeleteConversation}
        onRenameConversation={handleRenameConversation}
        documents={documents}
        activeDocumentId={activeDocumentId}
        onSelectDocument={handleSelectDocument}
        onDeleteDocument={handleDeleteDocument}
        onOpenUploadModal={() => setUploadModalOpen(true)}
        theme={theme}
        onToggleTheme={toggleTheme}
      />

      {/* Main Chat Interface */}
      <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        <ChatHeader
          activeConversation={activeConversation}
          documents={documents}
          activeDocumentId={activeDocumentId}
          onSelectDocument={handleSelectDocument}
          onOpenUploadModal={() => setUploadModalOpen(true)}
          onSummarizeDocument={handleSummarizeDocument}
          onExportChat={handleExportChat}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          theme={theme}
          onToggleTheme={toggleTheme}
        />

        <ChatWindow
          messages={currentMessages}
          loading={loading}
          hasDocuments={documents.length > 0}
          activeDocument={activeDoc}
          suggestedQuestions={suggestedQuestions}
          onSelectQuestion={handleSend}
          onOpenUploadModal={() => setUploadModalOpen(true)}
          onSummarizeDocument={handleSummarizeDocument}
          onRegenerate={handleRegenerate}
          searchQuery={searchQuery}
        />

        <ChatInput
          onSend={handleSend}
          loading={loading}
          hasDocuments={documents.length > 0}
          activeDocument={activeDoc}
          onOpenUploadModal={() => setUploadModalOpen(true)}
        />
      </div>

      {/* Upload PDF Modal */}
      <UploadArea
        isOpen={uploadModalOpen}
        onClose={() => setUploadModalOpen(false)}
        onUploadSuccess={handleUploadSuccess}
      />
    </main>
  );
}

export default MainLayout;
