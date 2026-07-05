/**
 * client.js — All backend API calls. Zero business logic here.
 * Frontend is a dumb terminal that displays what the backend returns.
 */

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function apiFetch(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  /** Health check */
  health: () => apiFetch("/health"),

  /** Session state */
  sessionStatus: () => apiFetch("/session/status"),

  /** Load sample JD */
  loadSampleJD: () => apiFetch("/jd/upload/sample", { method: "POST" }),

  /** Load sample resumes */
  loadSampleResumes: () => apiFetch("/resumes/upload/sample", { method: "POST" }),

  /** Upload raw JD text */
  uploadJDText: (rawText) =>
    apiFetch("/jd/upload", {
      method: "POST",
      body: JSON.stringify({ raw_text: rawText }),
    }),

  /** Upload resume files */
  uploadResumeFiles: (files) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return apiFetch("/resumes/upload", {
      method: "POST",
      headers: {},
      body: form,
    });
  },

  /** Main query endpoint — routes to correct agent handler */
  query: (queryText) =>
    apiFetch("/query", {
      method: "POST",
      body: JSON.stringify({ query: queryText }),
    }),

  /** Confirm or reject a shortlist */
  confirmShortlist: (sessionId, confirmed) =>
    apiFetch("/shortlist/confirm", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, confirmed }),
    }),
};
