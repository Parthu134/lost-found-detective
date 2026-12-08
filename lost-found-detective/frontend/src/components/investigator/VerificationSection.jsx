import { CheckCircle2 } from "lucide-react";
import { formatDateTime } from "../../utils/formatters";

export function VerificationSection({
  reviews,
  notifications,
  busy,
  onDecideVerification,
  onOpenRecovery,
}) {
  return (
    <>
      <div className="panel-card" style={{ marginBottom: 16 }}>
        <span className="eyebrow">OWNERSHIP VERIFICATION &amp; STAFF APPROVAL</span>
        <h2>Verification Cases (Private Clues Protected)</h2>
        <p className="detail-desc">
          Students answer private identifying clue checks to demonstrate ownership. Final ownership
          confirmation and physical handover require authorized campus staff approval.
        </p>
        {reviews.length === 0 ? (
          <p className="detail-desc">No potential matches awaiting ownership verification yet.</p>
        ) : (
          <div className="handover-list">
            {reviews.map((pair) => {
              const isVerified = pair.verification_status === "verified";
              return (
                <div key={pair.match_id} className="handover-row">
                  <div>
                    <b>
                      {pair.lost_item.title} ↔ {pair.found_item.title}
                    </b>
                    <small>
                      Lost Reporter: {pair.lost_item.reporter_name || "Student"} · Found Reporter:{" "}
                      {pair.found_item.reporter_name || "Finder"}
                    </small>
                    <small>
                      Verification State: <strong>{pair.verification_status.toUpperCase()}</strong>{" "}
                      · Notifications Sent: {pair.notifications_count}
                    </small>
                  </div>
                  <div className="handover-controls">
                    <span className={`review-badge ${isVerified ? "approved" : "further_review"}`}>
                      {pair.verification_status}
                    </span>
                    {!isVerified ? (
                      <>
                        <button
                          type="button"
                          className="primary"
                          disabled={busy}
                          onClick={() =>
                            onDecideVerification(pair.lost_item.id, pair.found_item.id, "verified")
                          }
                        >
                          <CheckCircle2 size={14} /> Confirm Ownership
                        </button>
                        <button
                          type="button"
                          className="secondary danger-btn"
                          disabled={busy}
                          onClick={() =>
                            onDecideVerification(pair.lost_item.id, pair.found_item.id, "failed")
                          }
                        >
                          Decline Claim
                        </button>
                      </>
                    ) : (
                      <button type="button" className="secondary" onClick={onOpenRecovery}>
                        Coordinate Handover
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <div className="panel-card">
        <span className="eyebrow">COMMUNICATION TRACKING</span>
        <h2>Email &amp; WhatsApp Delivery History</h2>
        {notifications.length === 0 ? (
          <p className="detail-desc">No notifications dispatched yet.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Match ID</th>
                  <th>Recipient</th>
                  <th>Channel</th>
                  <th>Template</th>
                  <th>Status</th>
                  <th>Provider ID / Error</th>
                  <th>Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {notifications.map((n) => (
                  <tr key={n.id}>
                    <td>{String(n.match_id).slice(0, 8)}</td>
                    <td>
                      {n.recipient_id} ({n.recipient_role})
                    </td>
                    <td>{n.channel}</td>
                    <td>{n.template_id}</td>
                    <td>
                      <span className={`delivery-badge ${n.delivery_status}`}>
                        {n.delivery_status}
                      </span>
                    </td>
                    <td>{n.provider_message_id || n.error_detail || "—"}</td>
                    <td>{formatDateTime(n.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
