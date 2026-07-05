/**
 * ChatWindow.jsx — Main chat interface.
 * Handles message list, input, and query submission.
 * All routing/agent logic is in the backend — this is a thin display layer.
 */
import { useRef, useEffect } from "react";
import MessageBubble from "./MessageBubble";

const STARTER_PROMPTS = [
  "how many applicants do we have?",
  "get me the top 5 candidates",
  "rewrite this JD for a startup",
  "what's the salary range for this role?",
  "generate interview questions for Alice Chen",
];

export default function ChatWindow({ messages, onSend, onConfirm, isLoading, inputValue, setInputValue }) {
  const bottomRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (inputValue.trim() && !isLoading) {
      onSend(inputValue.trim());
      setInputValue("");
    }
  };

  const handleStarterClick = (prompt) => {
    setInputValue(prompt);
    inputRef.current?.focus();
  };

  return (
    <div className="chat-window">
      <div className="messages-area">
        {messages.length === 0 && (
          <div className="empty-state">
            <div className="empty-icon">🤖</div>
            <h2>Recruitment AI Agent</h2>
            <p>Load your JD and resumes using the panel on the left, then ask me anything.</p>
            <div className="starter-prompts">
              <p className="starter-label">Try these queries:</p>
              {STARTER_PROMPTS.map((p) => (
                <button
                  key={p}
                  className="starter-chip"
                  onClick={() => handleStarterClick(p)}
                  id={`starter-${p.replace(/\s+/g, "-").slice(0, 30)}`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <MessageBubble
            key={i}
            message={{ ...msg, onConfirm }}
          />
        ))}

        {isLoading && (
          <MessageBubble
            message={{ role: "agent", content: "", loading: true }}
          />
        )}

        <div ref={bottomRef} />
      </div>

      <form className="input-area" onSubmit={handleSubmit} id="chat-input-form">
        <input
          ref={inputRef}
          id="chat-input"
          type="text"
          className="chat-input"
          placeholder="Ask the recruiter agent anything…"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          disabled={isLoading}
          autoComplete="off"
        />
        <button
          type="submit"
          className="send-btn"
          disabled={isLoading || !inputValue.trim()}
          id="send-button"
        >
          {isLoading ? (
            <span className="btn-spinner" />
          ) : (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="22" y1="2" x2="11" y2="13" />
              <polygon points="22 2 15 22 11 13 2 9 22 2" />
            </svg>
          )}
        </button>
      </form>
    </div>
  );
}
