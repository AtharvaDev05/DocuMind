const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

function getAuthHeaders(isJson = true) {
  const token = localStorage.getItem("access_token");
  const headers = {};
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  if (isJson) {
    headers["Content-Type"] = "application/json";
  }
  return headers;
}

// User / Auth
export async function getCurrentUser() {
  const token = localStorage.getItem("access_token");
  if (!token) return null;

  const res = await fetch(`${API_BASE_URL}/auth/me`, {
    headers: getAuthHeaders(true),
  });

  if (!res.ok) {
    if (res.status === 401) {
      localStorage.removeItem("access_token");
    }
    return null;
  }
  return res.json();
}

// Documents API
export async function fetchDocuments() {
  const res = await fetch(`${API_BASE_URL}/documents/`, {
    headers: getAuthHeaders(true),
  });
  if (!res.ok) throw new Error("Failed to load documents");
  return res.json();
}

export async function uploadDocument(file) {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE_URL}/upload/`, {
    method: "POST",
    headers: getAuthHeaders(false),
    body: formData,
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || "PDF upload failed");
  }
  return res.json();
}

export async function deleteDocument(documentId) {
  const res = await fetch(`${API_BASE_URL}/documents/${documentId}`, {
    method: "DELETE",
    headers: getAuthHeaders(true),
  });
  if (!res.ok) throw new Error("Failed to delete document");
  return res.json();
}

export async function renameDocument(documentId, filename) {
  const res = await fetch(`${API_BASE_URL}/documents/${documentId}`, {
    method: "PATCH",
    headers: getAuthHeaders(true),
    body: JSON.stringify({ filename }),
  });
  if (!res.ok) throw new Error("Failed to rename document");
  return res.json();
}

export async function fetchSuggestedQuestions(documentId) {
  const res = await fetch(`${API_BASE_URL}/documents/${documentId}/suggested-questions`, {
    headers: getAuthHeaders(true),
  });
  if (!res.ok) return [];
  return res.json();
}

export async function summarizeDocument(documentId) {
  const res = await fetch(`${API_BASE_URL}/documents/${documentId}/summarize`, {
    method: "POST",
    headers: getAuthHeaders(true),
  });
  if (!res.ok) throw new Error("Failed to generate summary");
  return res.json();
}

// Conversations API
export async function fetchConversations() {
  const res = await fetch(`${API_BASE_URL}/conversations/`, {
    headers: getAuthHeaders(true),
  });
  if (!res.ok) throw new Error("Failed to load conversations");
  return res.json();
}

export async function fetchConversation(conversationId) {
  const res = await fetch(`${API_BASE_URL}/conversations/${conversationId}`, {
    headers: getAuthHeaders(true),
  });
  if (!res.ok) throw new Error("Failed to load conversation details");
  return res.json();
}

export async function createConversation(title = null, documentId = null) {
  const res = await fetch(`${API_BASE_URL}/conversations/`, {
    method: "POST",
    headers: getAuthHeaders(true),
    body: JSON.stringify({
      title,
      document_id: documentId,
    }),
  });
  if (!res.ok) throw new Error("Failed to create conversation");
  return res.json();
}

export async function updateConversation(conversationId, { title, document_id }) {
  const res = await fetch(`${API_BASE_URL}/conversations/${conversationId}`, {
    method: "PATCH",
    headers: getAuthHeaders(true),
    body: JSON.stringify({
      title,
      document_id,
    }),
  });
  if (!res.ok) throw new Error("Failed to update conversation");
  return res.json();
}

export async function deleteConversation(conversationId) {
  const res = await fetch(`${API_BASE_URL}/conversations/${conversationId}`, {
    method: "DELETE",
    headers: getAuthHeaders(true),
  });
  if (!res.ok) throw new Error("Failed to delete conversation");
  return res.json();
}

// Query API (Non-Streaming)
export async function sendQuery({ question, conversationId = null, documentId = null }) {
  const res = await fetch(`${API_BASE_URL}/query/`, {
    method: "POST",
    headers: getAuthHeaders(true),
    body: JSON.stringify({
      question,
      conversation_id: conversationId,
      document_id: documentId,
    }),
  });

  if (!res.ok) {
    if (res.status === 429) {
      throw new Error("AI usage limit reached. Please try again shortly.");
    }
    if (res.status === 503) {
      throw new Error("The AI service is temporarily unavailable. Please try again in a moment.");
    }
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || "Failed to generate answer from documents.");
  }

  return res.json();
}

// Query API (Streaming via SSE)
export async function sendQueryStream({
  question,
  conversationId = null,
  documentId = null,
  onMetadata,
  onToken,
  onDone,
  onError,
}) {
  try {
    const res = await fetch(`${API_BASE_URL}/query/stream`, {
      method: "POST",
      headers: getAuthHeaders(true),
      body: JSON.stringify({
        question,
        conversation_id: conversationId,
        document_id: documentId,
      }),
    });

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({}));
      throw new Error(errorData.detail || `Server responded with ${res.status}`);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        const trimmed = line.trim();
        if (trimmed.startsWith("data:")) {
          try {
            const data = JSON.parse(trimmed.replace(/^data:\s*/, ""));
            if (data.type === "metadata" && onMetadata) {
              onMetadata(data);
            } else if (data.type === "token" && onToken) {
              onToken(data.text);
            } else if (data.type === "done" && onDone) {
              onDone(data);
            }
          } catch (e) {
            console.error("Error parsing SSE data frame:", e);
          }
        }
      }
    }
  } catch (err) {
    if (onError) onError(err);
    else throw err;
  }
}

export { API_BASE_URL };
