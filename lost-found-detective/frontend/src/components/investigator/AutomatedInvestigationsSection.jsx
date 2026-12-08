import { useMemo } from "react";
import { Calendar, MapPin, RotateCw, Sparkles, Tag } from "lucide-react";
import { formatDateTime } from "../../utils/formatters";

export function AutomatedInvestigationsSection({
  items,
  investigations,
  selectedLost,
  onSelectLost,
  onRerunInvestigation,
  onNavigateTab,
  busy,
}) {
  const lostItems = useMemo(
    () => items.filter((x) => x.item_type === "lost"),
    [items]
  );

  const visibleInvestigations = useMemo(() => {
    if (!selectedLost?.id) return investigations;
    return investigations.filter((inv) => inv.lost_item?.id === selectedLost.id);
  }, [investigations, selectedLost]);

  return (
    <>
      <div className="panel-card selector-bar">
        <div>
          <span className="eyebrow">AUTOMATED INVESTIGATION OUTCOMES</span>
          <h3>Potential Matches &amp; Verification Status</h3>
          <p className="detail-desc" style={{ margin: "4px 0 0" }}>
            Investigations run automatically whenever a lost or found report is submitted. Potential
            matches still require ownership verification and staff confirmation before handover.
          </p>
        </div>
        <div className="selector-controls">
          <select
            value={selectedLost?.id || ""}
            onChange={(e) => {
              const chosen = lostItems.find((x) => x.id === e.target.value);
              onSelectLost(chosen || null);
            }}
          >
            <option value="">All Lost Reports ({investigations.length})</option>
            {lostItems.map((l) => (
              <option key={l.id} value={l.id}>
                {l.title} ({l.location} · {l.status_label})
              </option>
            ))}
          </select>
          {selectedLost && (
            <button
              type="button"
              className="secondary"
              disabled={busy}
              onClick={() => onRerunInvestigation(selectedLost.id)}
            >
              <RotateCw size={14} className={busy ? "spin" : ""} /> Rerun Investigation
            </button>
          )}
        </div>
      </div>

      {visibleInvestigations.length === 0 ? (
        <div className="empty">
          <Sparkles size={30} />
          <b>No automated investigations recorded yet</b>
          <span>Investigations run automatically as soon as lost or found items are submitted.</span>
        </div>
      ) : (
        <div className="auto-inv-stack">
          {visibleInvestigations.map((inv) => {
            const lost = inv.lost_item;
            const candidates = inv.candidates || [];
            return (
              <div key={lost.id} className="panel-card auto-inv-card">
                <div className="auto-inv-lost-head">
                  <div className="auto-inv-lost-summary">
                    <img src={lost.image_url} alt={lost.title} className="auto-inv-thumb" />
                    <div>
                      <div className="match-review-meta">
                        <span className="eyebrow">LOST REPORT</span>
                        <span className="category-chip">
                          <Tag size={11} style={{ marginRight: 4 }} />
                          {lost.category}
                        </span>
                      </div>
                      <h3 style={{ margin: "4px 0" }}>{lost.title}</h3>
                      <p className="detail-desc" style={{ margin: "0 0 6px" }}>
                        {lost.description}
                      </p>
                      <div className="item-meta-pills">
                        <span>
                          <MapPin size={11} /> Lost Location: {lost.location}
                        </span>
                        <span>
                          <Calendar size={11} /> Reported: {formatDateTime(lost.reported_at)}
                        </span>
                      </div>
                    </div>
                  </div>
                  <span
                    className={`status-tag-pill ${
                      lost.status === "recovered" ? "ok" : candidates.length > 0 ? "warn" : ""
                    }`}
                  >
                    Investigation: {inv.investigation_status}
                  </span>
                </div>

                {candidates.length === 0 ? (
                  <div className="empty compact">
                    <b>No matching found reports identified yet</b>
                    <span>
                      New found item submissions are evaluated automatically as they arrive.
                    </span>
                  </div>
                ) : (
                  <div className="auto-cand-list">
                    {candidates.map((c) => {
                      const confClass = (c.confidence_level || "low").toLowerCase();
                      const isConfirmed =
                        c.verification_status === "verified" || c.found_item.status === "recovered";
                      return (
                        <div key={c.match_id} className="auto-cand-item">
                          <div className="auto-cand-banner">
                            <span
                              className={`review-badge ${
                                isConfirmed ? "approved" : "further_review"
                              }`}
                            >
                              {isConfirmed
                                ? "Confirmed Owner — Not Just a Candidate"
                                : "Potential Match — Ownership Verification Required"}
                            </span>
                            <span className={`confidence-badge ${confClass}`}>
                              {c.confidence_level} Confidence
                            </span>
                          </div>

                          <div className="auto-cand-body">
                            <img
                              src={c.found_item.image_url}
                              alt={c.found_item.title}
                              className="auto-inv-thumb"
                            />
                            <div style={{ flex: 1 }}>
                              <div className="match-review-meta">
                                <span className="eyebrow">MATCHING FOUND ITEM</span>
                                <span className="category-chip">{c.found_item.category}</span>
                              </div>
                              <h4 style={{ margin: "2px 0 4px" }}>{c.found_item.title}</h4>
                              <p className="detail-desc" style={{ margin: "0 0 8px" }}>
                                {c.human_explanation}
                              </p>
                              <div className="item-meta-pills">
                                <span>
                                  <MapPin size={11} /> Found Location: {c.found_item.location}
                                </span>
                                <span>
                                  <Calendar size={11} /> Reported:{" "}
                                  {formatDateTime(c.found_item.reported_at)}
                                </span>
                              </div>
                            </div>
                          </div>

                          <div className="auto-cand-status-row">
                            <span className="status-tag-pill ok">Investigation: Completed</span>
                            <span
                              className={`status-tag-pill ${
                                c.notification_status === "Sent" ? "ok" : ""
                              }`}
                            >
                              Notification: {c.notification_status}
                              {c.notification_channels?.length > 0
                                ? ` (${c.notification_channels.join(", ")})`
                                : ""}
                            </span>
                            <span className={`status-tag-pill ${isConfirmed ? "ok" : "warn"}`}>
                              Ownership: {c.ownership_state}
                            </span>
                            <button
                              type="button"
                              className="secondary"
                              style={{ marginLeft: "auto" }}
                              onClick={() => onNavigateTab(isConfirmed ? "recovery" : "verification")}
                            >
                              {isConfirmed ? "Open Handover" : "Go to Ownership Verification"}
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </>
  );
}
