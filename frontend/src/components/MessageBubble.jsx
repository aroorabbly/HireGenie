/**
 * MessageBubble.jsx — Renders a single chat message.
 * Shows routing badge, response text, candidate score cards, and web sources.
 * Dumb display component — no logic.
 */
import RoutingBadge from "./RoutingBadge";

function ScoreCard({ result }) {
  const pct = Math.round(result.match_score);
  const color =
    pct >= 75 ? "#10b981" : pct >= 50 ? "#f59e0b" : "#ef4444";

  return (
    <div className="score-card">
      <div className="score-card-header">
        <span className="candidate-name">{result.candidate_name}</span>
        <span className="score-badge" style={{ color, borderColor: color }}>
          {pct}/100
        </span>
      </div>
      <div className="score-bar-track">
        <div
          className="score-bar-fill"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
      <div className="score-skills">
        {result.matched_skills?.length > 0 && (
          <div className="skills-row">
            <span className="skills-label matched">✓</span>
            {result.matched_skills.slice(0, 5).map((s) => (
              <span key={s} className="skill-chip matched">{s}</span>
            ))}
          </div>
        )}
        {result.missing_skills?.length > 0 && (
          <div className="skills-row">
            <span className="skills-label missing">✗</span>
            {result.missing_skills.slice(0, 5).map((s) => (
              <span key={s} className="skill-chip missing">{s}</span>
            ))}
          </div>
        )}
      </div>
      {result.justification && (
        <p className="justification">{result.justification}</p>
      )}
    </div>
  );
}

function SourceList({ sources }) {
  if (!sources?.length) return null;
  return (
    <div className="sources-section">
      <p className="sources-label">🔗 Live web sources (Tavily):</p>
      {sources.slice(0, 3).map((s, i) => (
        <a
          key={i}
          href={s.url}
          target="_blank"
          rel="noreferrer"
          className="source-link"
        >
          {s.title || s.url}
        </a>
      ))}
    </div>
  );
}

export default function MessageBubble({ message }) {
  const { role, content, intent, usedLlm, matchedFastPath, data, requiresConfirmation, sessionId, onConfirm, loading } = message;

  const isUser = role === "user";

  if (loading) {
    return (
      <div className="message-bubble agent">
        <div className="thinking-indicator">
          <span></span><span></span><span></span>
          <p className="thinking-text">Routing query…</p>
        </div>
      </div>
    );
  }

  return (
    <div className={`message-bubble ${isUser ? "user" : "agent"}`}>
      {!isUser && intent && (
        <RoutingBadge
          intent={intent}
          usedLlm={usedLlm}
          matchedFastPath={matchedFastPath}
        />
      )}

      <div className="message-content">
        {typeof content === "string" && (
          <p className="message-text">{content}</p>
        )}
      </div>

      {/* Score cards for SCREEN results */}
      {data?.length > 0 && intent === "SCREEN" && (
        <div className="score-cards">
          {data.map((r) => (
            <ScoreCard key={r.candidate_id} result={r} />
          ))}
        </div>
      )}

      {/* Web sources for LIVE_LOOKUP */}
      {data?.sources && <SourceList sources={data.sources} />}

      {/* Confirmation buttons */}
      {requiresConfirmation && sessionId && (
        <div className="confirm-section">
          <p className="confirm-label">⚠️ Confirm shortlist before finalizing?</p>
          <div className="confirm-buttons">
            <button className="btn-confirm" onClick={() => onConfirm(sessionId, true)} id={`confirm-yes-${sessionId}`}>
              ✅ Confirm Shortlist
            </button>
            <button className="btn-reject" onClick={() => onConfirm(sessionId, false)} id={`confirm-no-${sessionId}`}>
              ❌ Reject
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
