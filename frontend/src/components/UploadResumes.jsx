/**
 * UploadResumes.jsx — Load sample 15 resumes or upload custom files.
 */
export default function UploadResumes({ onLoadSample, resumeCount, isLoading }) {
  return (
    <div className="upload-section">
      <div className="upload-header">
        <span className="upload-icon">👥</span>
        <span className="upload-title">Resumes</span>
        {resumeCount > 0 && (
          <span className="loaded-badge">✓ {resumeCount} loaded</span>
        )}
      </div>
      <button
        className="btn-primary"
        onClick={onLoadSample}
        disabled={isLoading || resumeCount > 0}
        id="load-sample-resumes-btn"
      >
        {isLoading
          ? "Parsing resumes…"
          : resumeCount > 0
          ? `${resumeCount} resumes loaded`
          : "Load 15 Sample Resumes"}
      </button>
      {resumeCount === 0 && (
        <p className="upload-hint">
          5 strong · 6 partial · 3 weak · 1 gap edge case
        </p>
      )}
      {resumeCount > 0 && (
        <p className="upload-hint">Ready for screening and counting queries</p>
      )}
    </div>
  );
}
