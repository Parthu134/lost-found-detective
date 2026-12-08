import { formatDateTime } from "../../utils/formatters";

export function AdminOverviewSection({ stats, activity }) {
  const safeStats = stats || {};
  const safeActivity = (activity || []).filter(
    (act) => String(act.title || "").trim().toLowerCase() !== "admin_login"
  );

  return (
    <>
      <div className="inv-stats-grid">
        <div className="stat">
          <span>Total Lost Reports</span>
          <b>{safeStats.total_lost_reports ?? 0}</b>
        </div>
        <div className="stat">
          <span>Total Found Reports</span>
          <b>{safeStats.total_found_reports ?? 0}</b>
        </div>
        <div className="stat">
          <span>Potential Matches Identified</span>
          <b>{safeStats.potential_matches ?? 0}</b>
        </div>
        <div className="stat">
          <span>Pending Ownership Verifications</span>
          <b>{safeStats.awaiting_ownership_verification ?? 0}</b>
        </div>
        <div className="stat">
          <span>Awaiting Handovers</span>
          <b>{safeStats.awaiting_handovers ?? 0}</b>
        </div>
        <div className="stat">
          <span>Successfully Recovered Items</span>
          <b>{safeStats.items_recovered ?? 0}</b>
        </div>
      </div>

      <div className="panel-card">
        <span className="eyebrow">REAL-TIME ACTIVITY</span>
        <h2>Recent Campus Activity</h2>
        {safeActivity.length === 0 ? (
          <p className="detail-desc">No activity recorded yet.</p>
        ) : (
          <div className="activity-feed">
            {safeActivity.map((act, idx) => (
              <div key={`${act.timestamp || idx}-${idx}`} className="activity-row">
                <div>
                  <b>{act.title}</b>
                  <small>{act.detail}</small>
                </div>
                <span className="act-time">{formatDateTime(act.timestamp)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
