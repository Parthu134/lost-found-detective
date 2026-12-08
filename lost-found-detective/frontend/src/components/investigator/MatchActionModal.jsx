import { useState } from "react";
import { AlertTriangle, CheckCircle2, Loader2, X } from "lucide-react";

export function MatchActionModal({ state, busy, onConfirm, onClose }) {
  const [notes, setNotes] = useState(state?.notes || "");
  if (!state) return null;

  const isReject = state.mode === "reject";

  async function handleSubmit(e) {
    e.preventDefault();
    const ok = await onConfirm({
      lostItemId: state.lostId,
      foundItemId: state.foundId,
      decision: isReject ? "rejected" : "further_review",
      notes: isReject ? "" : notes.trim(),
    });
    if (ok) {
      onClose();
    }
  }

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-card" style={{ maxWidth: 500 }}>
        <div className="modal-head">
          <div>
            <span className="eyebrow">
              {isReject ? "CONFIRM MATCH REJECTION" : "REQUEST ADDITIONAL REVIEW"}
            </span>
            <h3>
              {isReject ? "Reject This Potential Match?" : "Mark Match as Needs Review"}
            </h3>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={onClose}
            disabled={busy}
            aria-label="Close modal"
          >
            <X size={16} />
          </button>
        </div>

        <p className="detail-desc" style={{ marginTop: 0 }}>
          <strong>{state.lostTitle}</strong> ↔ <strong>{state.foundTitle}</strong>
        </p>

        <form onSubmit={handleSubmit} className="modal-form">
          {isReject ? (
            <div className="alert warn" style={{ marginBottom: 4 }}>
              <AlertTriangle size={17} />
              <span>
                This will mark the pair as <strong>REJECTED</strong> and remove it from your pending
                review queue. The original lost and found reports will be preserved.
              </span>
            </div>
          ) : (
            <label>
              Reason for Additional Review (Optional)
              <textarea
                rows={3}
                maxLength={500}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                disabled={busy}
                placeholder="Optional: note what details or follow-up check should be verified..."
              />
            </label>
          )}

          <div className="modal-actions">
            <button type="button" className="secondary" onClick={onClose} disabled={busy}>
              Cancel
            </button>
            <button
              type="submit"
              className={isReject ? "secondary danger-btn" : "primary"}
              disabled={busy}
            >
              {busy ? (
                <>
                  <Loader2 size={14} className="spin" />{" "}
                  {isReject ? "Rejecting..." : "Saving..."}
                </>
              ) : isReject ? (
                "Confirm Reject Match"
              ) : (
                <>
                  <CheckCircle2 size={14} /> Save as NEEDS_REVIEW
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
