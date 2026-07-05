/**
 * RoutingBadge.jsx — Visual indicator of the routing decision.
 * Shows intent + whether LLM was used for the core answer.
 * This is what judges see to verify routing works correctly.
 */

const INTENT_CONFIG = {
  COUNT: {
    label: "COUNT",
    sublabel: "no LLM",
    color: "#10b981",
    bg: "rgba(16,185,129,0.12)",
    border: "rgba(16,185,129,0.35)",
    icon: "⚡",
    description: "Pure Python — zero LLM calls",
  },
  SCREEN: {
    label: "RAG SCREEN",
    sublabel: "LLM justify",
    color: "#6366f1",
    bg: "rgba(99,102,241,0.12)",
    border: "rgba(99,102,241,0.35)",
    icon: "🔍",
    description: "RAG retrieval + deterministic scoring + grounded justification",
  },
  INGEST: {
    label: "INGEST",
    sublabel: "LLM extract",
    color: "#f59e0b",
    bg: "rgba(245,158,11,0.12)",
    border: "rgba(245,158,11,0.35)",
    icon: "📥",
    description: "LLM structured extraction from raw text",
  },
  GENERATE: {
    label: "LLM GENERATE",
    sublabel: "grounded",
    color: "#ec4899",
    bg: "rgba(236,72,153,0.12)",
    border: "rgba(236,72,153,0.35)",
    icon: "✍️",
    description: "LLM generation grounded in structured data",
  },
  LIVE_LOOKUP: {
    label: "WEB SEARCH",
    sublabel: "Tavily",
    color: "#0ea5e9",
    bg: "rgba(14,165,233,0.12)",
    border: "rgba(14,165,233,0.35)",
    icon: "🌐",
    description: "Live Tavily web search — not RAG, not training data",
  },
  UNKNOWN: {
    label: "UNKNOWN",
    sublabel: "retry",
    color: "#94a3b8",
    bg: "rgba(148,163,184,0.12)",
    border: "rgba(148,163,184,0.35)",
    icon: "❓",
    description: "Could not classify intent",
  },
};

export default function RoutingBadge({ intent, usedLlm, matchedFastPath, reasoning }) {
  const cfg = INTENT_CONFIG[intent] || INTENT_CONFIG.UNKNOWN;

  return (
    <div className="routing-badge" title={cfg.description}>
      <span className="badge-icon">{cfg.icon}</span>
      <div className="badge-labels">
        <span className="badge-intent" style={{ color: cfg.color }}>
          {cfg.label}
        </span>
        <span className="badge-sublabel">{cfg.sublabel}</span>
      </div>
      {matchedFastPath !== undefined && (
        <span
          className="badge-fastpath"
          title={matchedFastPath ? "Matched fast-path rule (no LLM for routing)" : "LLM classifier used"}
        >
          {matchedFastPath ? "⚡ fast-path" : "🤖 LLM routed"}
        </span>
      )}
      {usedLlm !== undefined && (
        <span
          className={`badge-llm ${usedLlm ? "llm-yes" : "llm-no"}`}
          title={usedLlm ? "LLM was used for the answer" : "No LLM used for the answer"}
        >
          {usedLlm ? "LLM ✓" : "NO LLM ✓"}
        </span>
      )}
    </div>
  );
}
