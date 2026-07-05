/**
 * ConfirmShortlistModal.jsx — Modal shown when SCREEN returns requires_confirmation=true.
 * Purely display — calls onConfirm/onReject callbacks. No logic.
 */
export default function ConfirmShortlistModal({ isOpen, sessionId, candidates, onConfirm, onReject }) {
  if (!isOpen) return null;

  return (
    <div className="modal-overlay" id="confirm-shortlist-modal">
      <div className="modal-box">
        <div className="modal-header">
          <span className="modal-icon">📋</span>
          <h3>Confirm Shortlist</h3>
        </div>
        <p className="modal-subtitle">
          Review {candidates?.length || 0} candidates before finalizing the shortlist.
          This action cannot be undone once confirmed.
        </p>
        <div className="modal-candidates">
          {candidates?.map((c, i) => (
            <div key={c.candidate_id || i} className="modal-candidate-row">
              <span className="modal-rank">#{i + 1}</span>
              <span className="modal-name">{c.candidate_name}</span>
              <span className="modal-score">{c.match_score?.toFixed(1)}/100</span>
            </div>
          ))}
        </div>
        <div className="modal-actions">
          <button
            className="btn-confirm"
            onClick={() => onConfirm(sessionId)}
            id="modal-confirm-btn"
          >
            ✅ Confirm & Finalize
          </button>
          <button
            className="btn-reject"
            onClick={() => onReject(sessionId)}
            id="modal-reject-btn"
          >
            ❌ Reject
          </button>
        </div>
      </div>
    </div>
  );
}
