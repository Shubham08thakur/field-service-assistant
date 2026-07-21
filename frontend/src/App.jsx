import { useState, useRef, useEffect } from "react";

const API_URL = "http://localhost:8000/api/chat";

function getSessionId() {
  let id = localStorage.getItem("session_id");
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem("session_id", id);
  }
  return id;
}

export default function App() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hi, I'm your field-service assistant. Ask me about your work orders, or anything from the maintenance knowledge base.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const sessionId = useRef(getSessionId());
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function sendMessage() {
    const text = input.trim();
    if (!text || loading) return;

    setMessages((m) => [...m, { role: "user", content: text }]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId.current, message: text }),
      });
      const data = await res.json();
      setMessages((m) => [...m, { role: "assistant", content: data.reply }]);
    } catch (err) {
      setMessages((m) => [
        ...m,
        { role: "assistant", content: "Error reaching the assistant backend. Is it running on port 8000?" },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  return (
    <div style={styles.page}>
      <div style={styles.chatWindow}>
        <div style={styles.header}>Field-Service Assistant</div>
        <div style={styles.messages}>
          {messages.map((m, i) => (
            <div
              key={i}
              style={{
                ...styles.bubble,
                alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                background: m.role === "user" ? "#2563eb" : "#e5e7eb",
                color: m.role === "user" ? "#fff" : "#111",
              }}
            >
              {m.content}
            </div>
          ))}
          {loading && <div style={{ ...styles.bubble, alignSelf: "flex-start", background: "#e5e7eb" }}>…</div>}
          <div ref={bottomRef} />
        </div>
        <div style={styles.inputRow}>
          <textarea
            style={styles.input}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about a work order, or type a request…"
            rows={2}
          />
          <button style={styles.button} onClick={sendMessage} disabled={loading}>
            Send
          </button>
        </div>
      </div>
    </div>
  );
}

const styles = {
  page: {
    display: "flex",
    justifyContent: "center",
    padding: "2rem",
    fontFamily: "system-ui, sans-serif",
    background: "#f3f4f6",
    minHeight: "100vh",
  },
  chatWindow: {
    width: "100%",
    maxWidth: 640,
    background: "#fff",
    borderRadius: 12,
    boxShadow: "0 1px 4px rgba(0,0,0,0.1)",
    display: "flex",
    flexDirection: "column",
    height: "80vh",
  },
  header: {
    padding: "1rem",
    borderBottom: "1px solid #e5e7eb",
    fontWeight: 600,
  },
  messages: {
    flex: 1,
    overflowY: "auto",
    padding: "1rem",
    display: "flex",
    flexDirection: "column",
    gap: "0.5rem",
  },
  bubble: {
    padding: "0.6rem 0.9rem",
    borderRadius: 10,
    maxWidth: "75%",
    whiteSpace: "pre-wrap",
  },
  inputRow: {
    display: "flex",
    gap: "0.5rem",
    padding: "1rem",
    borderTop: "1px solid #e5e7eb",
  },
  input: {
    flex: 1,
    padding: "0.5rem",
    borderRadius: 8,
    border: "1px solid #d1d5db",
    resize: "none",
    fontFamily: "inherit",
  },
  button: {
    padding: "0 1rem",
    borderRadius: 8,
    border: "none",
    background: "#2563eb",
    color: "#fff",
    cursor: "pointer",
  },
};
