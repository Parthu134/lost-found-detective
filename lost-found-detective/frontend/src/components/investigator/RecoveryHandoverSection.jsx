import { useState } from "react";
import { ClipboardCheck } from "lucide-react";
import { formatDateTime } from "../../utils/formatters";

export function RecoveryHandoverSection({ recoveryData, busy, onConfirmHandover }) {
  const [handoverNotes, setHandoverNotes] = useState({});
  const pendingHandovers = recoveryData?.pending_handovers || [];
  const recoveredItems = recoveryData?.recovered_items || [];

  return (
    <>
      <div className="panel-card" style={{ marginBottom: 16 }}>
        <span className="eyebrow">PENDING HANDOVERS</span>
        <h2>Coordinate Physical Handover</h2>
        {pendingHandovers.length === 0 ? (
          <p className="detail-desc">No pending handovers right now.</p>
        ) : (
          <div className="handover-list">
            {pendingHandovers.map((h) => {
              const isVerified = h.verification_status === "verified";
              return (
                <div key={h.match_id} className="handover-row">
                  <div>
                    <b>
                      {h.lost_item.title} ↔ {h.found_item.title}
                    </b>
                    <small>
                      Verification Status:{" "}
                      <strong>{h.verification_status.toUpperCase()}</strong>
                    </small>
                    {!isVerified && (
                      <small className="warn-text">
                        Recovery blocked until claimant completes ownership verification.
                      </small>
                    )}
                  </div>
                  <div className="handover-controls">
                    <input
                      value={handoverNotes[h.match_id] || ""}
                      onChange={(e) =>
                        setHandoverNotes((prev) => ({
                          ...prev,
                          [h.match_id]: e.target.value,
                        }))
                      }
                      placeholder="Student ID / desk handover notes"
                    />
                    <button
                      className="recover-btn"
                      disabled={!isVerified || busy}
                      onClick={() =>
                        onConfirmHandover(
                          h.found_item.id,
                          h.lost_item.id,
                          handoverNotes[h.match_id] || ""
                        )
                      }
                    >
                      <ClipboardCheck size={15} /> Confirm Handover &amp; Recover
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <div className="panel-card">
        <span className="eyebrow">MINIMAL RECOVERY LEDGER</span>
        <h2>Completed Recoveries ({recoveredItems.length})</h2>
        {recoveredItems.length === 0 ? (
          <p className="detail-desc">No completed recoveries recorded yet.</p>
        ) : (
          <div className="activity-feed">
            {recoveredItems.map((rec) => (
              <div key={rec.id || rec.recovery_ref} className="activity-row">
                <div>
                  <b>
                    {rec.recovery_ref ? `[${rec.recovery_ref}] ` : ""}
                    {rec.title}
                  </b>
                  <small>
                    Category: {rec.category || "Campus Item"} · Status:{" "}
                    {rec.recovery_status || "RETURNED_TO_OWNER"} · Handover Confirmed:{" "}
                    {rec.handover_confirmed ? "Yes" : "Pending"}
                  </small>
                </div>
                <span className="act-time">{formatDateTime(rec.recovered_at || rec.created_at)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
