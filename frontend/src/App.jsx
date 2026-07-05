/**
 * App.jsx — Root application component.
 * Manages state and orchestrates components. All AI logic is in the backend.
 */
import { useState, useEffect } from "react";
import { api } from "./api/client";
import ChatWindow from "./components/ChatWindow";
import UploadJD from "./components/UploadJD";
import UploadResumes from "./components/UploadResumes";
import ConfirmShortlistModal from "./components/ConfirmShortlistModal";

export default function App() {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [inputValue, setInputValue] = useState("");
  const [jdLoaded, setJdLoaded] = useState(false);
  const [resumeCount, setResumeCount] = useState(0);
  const [jdLoadingStatus, setJdLoadingStatus] = useState(false);
  const [resumeLoadingStatus, setResumeLoadingStatus] = useState(false);
  const [serverOnline, setServerOnline] = useState(null);
  const [modal, setModal] = useState({ open: false, sessionId: null, candidates: [] });

  // Check server health on mount
  useEffect(() => {
    api.health()
      .then((data) => {
        setServerOnline(true);
        setJdLoaded(data.jd_loaded > 0);
        setResumeCount(data.resumes_loaded);
      })
      .catch(() => setServerOnline(false));
  }, []);

  const addMessage = (role, content, extras = {}) => {
    setMessages((prev) => [...prev, { role, content, ...extras }]);
  };

  const handleLoadSampleJD = async () => {
    setJdLoadingStatus(true);
    try {
      const jd = await api.loadSampleJD();
      setJdLoaded(true);
      addMessage("agent", `✅ Job Description loaded: **${jd.role_title}**\nRequired skills: ${jd.required_skills.join(", ")}\nExperience: ${jd.min_experience_years}–${jd.max_experience_years || "open"} years`, {
        intent: "INGEST",
        usedLlm: true,
        matchedFastPath: false,
      });
    } catch (e) {
      addMessage("agent", `❌ Failed to load JD: ${e.message}`, { intent: "INGEST", usedLlm: false });
    } finally {
      setJdLoadingStatus(false);
    }
  };

  const handleLoadSampleResumes = async () => {
    setResumeLoadingStatus(true);
    addMessage("agent", "⏳ Parsing 15 resumes via LLM extraction + local embeddings. This may take 2–5 minutes…", { intent: "INGEST", usedLlm: true });
    try {
      const result = await api.loadSampleResumes();
      setResumeCount(result.loaded);
      addMessage("agent", `✅ Loaded ${result.loaded} resumes:\n${result.resumes.map(r => `• ${r.candidate_name} (${r.experience_years} yrs)`).join("\n")}`, {
        intent: "INGEST",
        usedLlm: true,
        matchedFastPath: false,
      });
    } catch (e) {
      addMessage("agent", `❌ Failed to load resumes: ${e.message}`, { intent: "INGEST", usedLlm: false });
    } finally {
      setResumeLoadingStatus(false);
    }
  };

  const handleSend = async (queryText) => {
    addMessage("user", queryText);
    setIsLoading(true);

    try {
      const result = await api.query(queryText);

      let responseText = typeof result.response === "string"
        ? result.response
        : JSON.stringify(result.response, null, 2);

      let data = result.data;
      if (result.intent === "SCREEN" && result.data) {
        data = Array.isArray(result.data) ? result.data : [];
      }

      const msgExtras = {
        intent: result.intent,
        usedLlm: result.used_llm_for_answer,
        matchedFastPath: result.router_decision?.matched_fast_path,
        data: data,
        requiresConfirmation: result.requires_confirmation,
        sessionId: result.session_id,
      };

      addMessage("agent", responseText, msgExtras);

      // Show modal if confirmation required
      if (result.requires_confirmation && result.session_id && data?.length > 0) {
        setModal({ open: true, sessionId: result.session_id, candidates: data });
      }

      // Update status after query
      const status = await api.sessionStatus().catch(() => null);
      if (status) {
        setJdLoaded(!!status.jd);
        setResumeCount(status.resume_count);
      }
    } catch (e) {
      addMessage("agent", `❌ Error: ${e.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleConfirmShortlist = async (sessionId, confirmed) => {
    try {
      const result = await api.confirmShortlist(sessionId, confirmed);
      addMessage("agent", result.message, {
        intent: "SCREEN",
        usedLlm: false,
        matchedFastPath: true,
      });
      setModal({ open: false, sessionId: null, candidates: [] });
    } catch (e) {
      addMessage("agent", `❌ Confirmation error: ${e.message}`);
    }
  };

  const handleModalConfirm = (sessionId) => handleConfirmShortlist(sessionId, true);
  const handleModalReject = (sessionId) => handleConfirmShortlist(sessionId, false);

  return (
    <div className="app-layout">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <span className="logo-icon">🤖</span>
          <div>
            <p className="logo-title">RecruitGPT</p>
            <p className="logo-sub">AI Recruitment Agent</p>
          </div>
        </div>

        {/* Server status */}
        <div className={`server-status ${serverOnline === true ? "online" : serverOnline === false ? "offline" : "checking"}`}>
          <span className="status-dot" />
          {serverOnline === true ? "Backend connected" : serverOnline === false ? "Backend offline — start server" : "Connecting…"}
        </div>

        <div className="sidebar-section">
          <p className="sidebar-section-title">DATA SOURCES</p>
          <UploadJD
            onLoadSample={handleLoadSampleJD}
            jdLoaded={jdLoaded}
            isLoading={jdLoadingStatus}
          />
          <UploadResumes
            onLoadSample={handleLoadSampleResumes}
            resumeCount={resumeCount}
            isLoading={resumeLoadingStatus}
          />
        </div>

        <div className="sidebar-section routing-legend">
          <p className="sidebar-section-title">ROUTING LEGEND</p>
          {[
            { color: "#10b981", label: "COUNT", desc: "No LLM" },
            { color: "#6366f1", label: "SCREEN", desc: "RAG + Score" },
            { color: "#ec4899", label: "GENERATE", desc: "LLM grounded" },
            { color: "#0ea5e9", label: "LIVE_LOOKUP", desc: "Tavily search" },
            { color: "#f59e0b", label: "INGEST", desc: "LLM extract" },
          ].map(({ color, label, desc }) => (
            <div key={label} className="legend-row">
              <span className="legend-dot" style={{ background: color }} />
              <span className="legend-label">{label}</span>
              <span className="legend-desc">{desc}</span>
            </div>
          ))}
        </div>
      </aside>

      {/* Main chat area */}
      <main className="main-area">
        <header className="chat-header">
          <h1>Recruitment AI Agent</h1>
          <p>All routing decisions visible in real-time · Hackathon Demo</p>
        </header>
        <ChatWindow
          messages={messages}
          onSend={handleSend}
          onConfirm={handleConfirmShortlist}
          isLoading={isLoading}
          inputValue={inputValue}
          setInputValue={setInputValue}
        />
      </main>

      <ConfirmShortlistModal
        isOpen={modal.open}
        sessionId={modal.sessionId}
        candidates={modal.candidates}
        onConfirm={handleModalConfirm}
        onReject={handleModalReject}
      />
    </div>
  );
}
