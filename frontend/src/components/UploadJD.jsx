/**
 * UploadJD.jsx — Upload or load sample job description.
 */
export default function UploadJD({ onLoadSample, onUploadText, jdLoaded, isLoading }) {
  return (
    <div className="upload-section">
      <div className="upload-header">
        <span className="upload-icon">📋</span>
        <span className="upload-title">Job Description</span>
        {jdLoaded && <span className="loaded-badge">✓ Loaded</span>}
      </div>
      <button
        className="btn-primary"
        onClick={onLoadSample}
        disabled={isLoading}
        id="load-sample-jd-btn"
      >
        {isLoading ? "Loading…" : "Load Sample JD"}
      </button>
      <p className="upload-hint">Backend Engineer — Python/FastAPI/PostgreSQL/AWS</p>
    </div>
  );
}
