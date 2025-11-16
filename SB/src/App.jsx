import React, { useState, useRef, useEffect } from "react";
import "./App.css";

const API_CONFIG = {
  uploadEndpoint: "/api/upload",
  chatEndpoint: "/api/chat",
};

function createId() {
  if (window.crypto?.randomUUID) return window.crypto.randomUUID();
  return String(Date.now()) + Math.random().toString(16).slice(2);
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState("");
  const [urlInput, setUrlInput] = useState("");
  const [attachments, setAttachments] = useState([]);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState(null);

  const messagesEndRef = useRef(null);

  const imageInputRef = useRef(null);
  const docInputRef = useRef(null);
  const audioInputRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleTextKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!isSending) handleSend();
    }
  };

  const handleFileChange = (type, files) => {
    if (!files || files.length === 0) return;

    const newAttachments = Array.from(files).map((file) => ({
      id: createId(),
      type,
      name: file.name,
      file,
      mimeType: file.type,
      sizeBytes: file.size,
    }));

    setAttachments((prev) => [...prev, ...newAttachments]);

    if (type === "image" && imageInputRef.current) imageInputRef.current.value = "";
    if (type === "document" && docInputRef.current) docInputRef.current.value = "";
    if (type === "audio" && audioInputRef.current) audioInputRef.current.value = "";
  };

  const handleAddUrl = () => {
    const trimmed = urlInput.trim();
    if (!trimmed) return;

    const url =
      trimmed.startsWith("http://") || trimmed.startsWith("https://")
        ? trimmed
        : `https://${trimmed}`;

    setAttachments((prev) => [
      ...prev,
      { id: createId(), type: "url", url, name: url },
    ]);

    setUrlInput("");
  };

  const handleRemoveAttachment = (id) => {
    setAttachments((prev) => prev.filter((a) => a.id !== id));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!isSending) handleSend();
  };

  const handleSend = async () => {
    setError(null);
    const trimmedText = inputText.trim();
    const hasAttachments = attachments.length > 0;

    if (!trimmedText && !hasAttachments) return;

    setIsSending(true);

    try {
      const userMessage = {
        id: createId(),
        role: "user",
        text: trimmedText,
        attachments,
        createdAt: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, userMessage]);
      setInputText("");
      setAttachments([]);

      const uploadedAttachments = await mockUploadAttachments(
        userMessage.attachments
      );

      const assistantResponse = await mockChatRequest({
        text: userMessage.text,
        attachments: uploadedAttachments,
      });

      const assistantMessage = {
        id: createId(),
        role: "assistant",
        text: assistantResponse.text,
        attachments: assistantResponse.attachments,
        createdAt: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      console.error(err);
      setError("Something went wrong. Please try again.");
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="page">
      <div className="chat-shell">
        <header className="chat-header">
          <div className="chat-title-row">
            <div className="chat-avatar">SB</div>
            <div>
              <h1 className="chat-title">Second Brain Chat</h1>
              <p className="chat-subtitle">
                Ask questions, upload context, and chat with your AI.
              </p>
            </div>
          </div>
        </header>

        <main className="chat-main">
          <div className="messages-panel">
            {messages.length === 0 && (
              <div className="empty-state">
                <p className="empty-title">Start a conversation</p>
                <p className="empty-text">
                  Paste a URL, drop files, or ask{" "}
                  <span className="empty-highlight">
                    &quot;What did I work on last week?&quot;
                  </span>
                  .
                </p>
              </div>
            )}

            {messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}

            <div ref={messagesEndRef} />
          </div>

          {isSending && (
            <div className="typing-indicator">
              <span className="dot" />
              <span className="dot" />
              <span className="dot" />
              <span className="typing-text">Thinking…</span>
            </div>
          )}

          <form className="composer" onSubmit={handleSubmit}>
            {attachments.length > 0 && (
              <div className="attachments-preview">
                {attachments.map((att) => (
                  <AttachmentChip
                    key={att.id}
                    attachment={att}
                    onRemove={() => handleRemoveAttachment(att.id)}
                  />
                ))}
              </div>
            )}

            <div className="url-row">
              <input
                type="text"
                className="url-input"
                placeholder="Paste a URL (docs, Notion, GitHub...) and click Add URL"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
              />
              <button
                type="button"
                className="btn secondary"
                onClick={handleAddUrl}
                disabled={!urlInput.trim()}
              >
                Add URL
              </button>
            </div>

            <div className="composer-row">
              <div className="attach-group">
                <button
                  type="button"
                  className="icon-btn"
                  onClick={() => imageInputRef.current?.click()}
                  title="Attach images"
                >
                  🖼
                </button>
                <input
                  ref={imageInputRef}
                  type="file"
                  accept="image/png,image/jpeg,image/jpg"
                  multiple
                  hidden
                  onChange={(e) => handleFileChange("image", e.target.files)}
                />

                <button
                  type="button"
                  className="icon-btn"
                  onClick={() => docInputRef.current?.click()}
                  title="Attach documents"
                >
                  📄
                </button>
                <input
                  ref={docInputRef}
                  type="file"
                  accept=".pdf,.doc,.docx,.txt,.md,application/pdf"
                  multiple
                  hidden
                  onChange={(e) => handleFileChange("document", e.target.files)}
                />

                <button
                  type="button"
                  className="icon-btn"
                  onClick={() => audioInputRef.current?.click()}
                  title="Attach audio"
                >
                  🎧
                </button>
                <input
                  ref={audioInputRef}
                  type="file"
                  accept="audio/*"
                  multiple
                  hidden
                  onChange={(e) => handleFileChange("audio", e.target.files)}
                />
              </div>

              <textarea
                className="message-input"
                rows={2}
                placeholder="Type a message (Enter to send, Shift+Enter for newline)…"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                onKeyDown={handleTextKeyDown}
              />

              <button
                type="submit"
                className="btn primary"
                disabled={isSending || (!inputText.trim() && attachments.length === 0)}
              >
                {isSending ? "Sending…" : "Send"}
              </button>
            </div>

            {error && <div className="error-banner">{error}</div>}
          </form>
        </main>
      </div>
    </div>
  );
}

/* ---------- mock backend (swap with real API later) ---------- */

async function mockUploadAttachments(attachments) {
  await new Promise((resolve) => setTimeout(resolve, 500));
  return attachments.map((att) =>
    att.file && !att.url
      ? {
          ...att,
          url: `https://fake-storage.example.com/${encodeURIComponent(
            att.file.name
          )}`,
        }
      : att
  );
}

async function mockChatRequest({ text, attachments }) {
  await new Promise((resolve) => setTimeout(resolve, 700));

  const hasImage = attachments.some((a) => a.type === "image");
  const hasDoc = attachments.some((a) => a.type === "document");
  const hasAudio = attachments.some((a) => a.type === "audio");
  const hasUrl = attachments.some((a) => a.type === "url");

  const parts = [];
  if (text) parts.push(`You said: "${text}"`);
  if (hasImage) parts.push("I see you attached image(s).");
  if (hasDoc) parts.push("I see you attached document(s).");
  if (hasAudio) parts.push("I see you attached audio file(s).");
  if (hasUrl) parts.push("I see you shared URL(s).");

  return {
    text: parts.length ? parts.join(" ") : "I received your message.",
    attachments: [],
  };
}

/* ---------- UI pieces ---------- */

function MessageBubble({ message }) {
  const isUser = message.role === "user";
  const created = new Date(message.createdAt);

  return (
    <div className={`message-row ${isUser ? "row-right" : "row-left"}`}>
      <div className={`bubble ${isUser ? "bubble-user" : "bubble-assistant"}`}>
        <div className="bubble-meta">
          <span className="bubble-role">{isUser ? "You" : "Assistant"}</span>
          <span className="bubble-time">
            {created.toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
            })}
          </span>
        </div>
        {message.text && <p className="bubble-text">{message.text}</p>}

        {message.attachments?.length > 0 && (
          <div className="bubble-attachments">
            {message.attachments.map((att) => (
              <BubbleAttachment key={att.id} attachment={att} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function AttachmentChip({ attachment, onRemove }) {
  const label =
    attachment.type === "url"
      ? attachment.url
      : attachment.name || "Attachment";

  const typeIcon =
    attachment.type === "image"
      ? "🖼"
      : attachment.type === "audio"
      ? "🎧"
      : attachment.type === "document"
      ? "📄"
      : "🔗";

  const sizeKb =
    attachment.sizeBytes != null
      ? `${Math.round(attachment.sizeBytes / 1024)} KB`
      : null;

  return (
    <div className="chip">
      <span className="chip-icon">{typeIcon}</span>
      <span className="chip-label" title={label || ""}>
        {label}
      </span>
      {sizeKb && <span className="chip-size">({sizeKb})</span>}
      <button type="button" className="chip-x" onClick={onRemove}>
        ✕
      </button>
    </div>
  );
}

function BubbleAttachment({ attachment }) {
  const typeIcon =
    attachment.type === "image"
      ? "🖼"
      : attachment.type === "audio"
      ? "🎧"
      : attachment.type === "document"
      ? "📄"
      : "🔗";

  if (attachment.type === "image" && attachment.file) {
    const objectUrl = URL.createObjectURL(attachment.file);
    return (
      <div className="bubble-attachment">
        <img
          src={objectUrl}
          alt={attachment.name || "image"}
          className="thumb"
        />
        <span className="bubble-attachment-name">{attachment.name}</span>
      </div>
    );
  }

  if (attachment.type === "url" && attachment.url) {
    return (
      <div className="bubble-attachment">
        <span className="bubble-attachment-icon">{typeIcon}</span>
        <a href={attachment.url} target="_blank" rel="noreferrer">
          {attachment.url}
        </a>
      </div>
    );
  }

  return (
    <div className="bubble-attachment">
      <span className="bubble-attachment-icon">{typeIcon}</span>
      <span className="bubble-attachment-name">
        {attachment.name || "Attachment"}
      </span>
    </div>
  );
}
