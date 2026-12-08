import { useMemo, useState } from "react";
import {
  AlertCircle,
  Building2,
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  Loader2,
  Mail,
  MapPin,
  MessageSquare,
  Phone,
  RotateCw,
  Search,
  Send,
  ShieldCheck,
  Sparkles,
  Tag,
  Users,
  XCircle,
} from "lucide-react";
import { ColorChip } from "../components/common/ColorChip";
import { MatchActionModal } from "../components/investigator/MatchActionModal";
import { NotificationComposerModal } from "../components/investigator/NotificationComposerModal";
import { EvidenceBreakdown } from "../components/matches/EvidenceBreakdown";
import { CATEGORIES } from "../config/env";
import { useDetective } from "../context/DetectiveContext";
import { formatDateTime } from "../utils/formatters";

const LOST_STATUS_OPTIONS = [
  { value: "reported", label: "Reported" },
  { value: "searching", label: "Searching" },
  { value: "possible_match_found", label: "Possible Match Found" },
  { value: "verification_pending", label: "Verification Pending" },
];

const FOUND_STATUS_OPTIONS = [
  { value: "reported", label: "Reported" },
  { value: "under_investigation", label: "Under Investigation" },
  { value: "potential_owner_found", label: "Potential Owner Found" },
  { value: "handover_pending", label: "Handover Pending" },
];

function formatReviewBadge(status) {
  if (status === "approved") return "APPROVED";
  if (status === "further_review") return "NEEDS_REVIEW";
  if (status === "rejected") return "REJECTED";
  return "PENDING REVIEW";
}

function getUserInitials(fullName, email) {
  const source = (fullName || email || "U").trim();
  const parts = source.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

export function InvestigatorConsole() {
  const {
    authUser,
    isAdmin,
    investigatorTab,
    setInvestigatorTab,
    investigatorOverview,
    investigatorItems,
    investigatorReviews,
    investigatorNotifications,
    investigatorRecovery,
    investigatorData,
    selectedLost,
    adminUsers,
    adminSettings,
    investigatorBusy,
    pendingReviewKey,
    pendingRoleUserId,
    loadInvestigatorMatches,
    updateInvestigatorStatus,
    decideMatchReview,
    previewNotifications,
    dispatchNotifications,
    coordinateHandover,
    changeUserRole,
  } = useDetective();

  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [searchQ, setSearchQ] = useState("");
  const [catFilter, setCatFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [locFilter, setLocFilter] = useState("");
  const [composerState, setComposerState] = useState(null);
  const [reviewModalState, setReviewModalState] = useState(null);
  const [handoverNotes, setHandoverNotes] = useState({});

  const filteredLost = useMemo(
    () =>
      investigatorItems
        .filter((x) => x.item_type === "lost")
        .filter((x) => (catFilter === "all" ? true : x.category === catFilter))
        .filter((x) => (statusFilter === "all" ? true : x.workflow_status === statusFilter))
        .filter((x) =>
          locFilter.trim()
            ? (x.location || "").toLowerCase().includes(locFilter.trim().toLowerCase())
            : true
        )
        .filter((x) => {
          const q = searchQ.trim().toLowerCase();
          if (!q) return true;
          return (
            (x.title || "").toLowerCase().includes(q) ||
            (x.description || "").toLowerCase().includes(q) ||
            (x.reporter_name || "").toLowerCase().includes(q)
          );
        }),
    [investigatorItems, catFilter, statusFilter, locFilter, searchQ]
  );

  const filteredFound = useMemo(
    () =>
      investigatorItems
        .filter((x) => x.item_type === "found")
        .filter((x) => (catFilter === "all" ? true : x.category === catFilter))
        .filter((x) => (statusFilter === "all" ? true : x.workflow_status === statusFilter))
        .filter((x) =>
          locFilter.trim()
            ? (x.location || "").toLowerCase().includes(locFilter.trim().toLowerCase())
            : true
        )
        .filter((x) => {
          const q = searchQ.trim().toLowerCase();
          if (!q) return true;
          return (
            (x.title || "").toLowerCase().includes(q) ||
            (x.description || "").toLowerCase().includes(q) ||
            (x.reporter_name || "").toLowerCase().includes(q)
          );
        }),
    [investigatorItems, catFilter, statusFilter, locFilter, searchQ]
  );

  const stats = investigatorOverview?.stats || {};
  const activity = (investigatorOverview?.recent_activity || []).filter(
    (act) => String(act.title || "").trim().toLowerCase() !== "admin_login"
  );
  const activeReviews = useMemo(
    () => investigatorReviews.filter((pair) => pair.review_status !== "rejected"),
    [investigatorReviews]
  );

  return (
    <section>
      {authUser?.must_change_password && (
        <div className="alert warn">
          <AlertCircle size={17} />
          <span>
            Development admin credentials are active. Change the administrator password and disable{" "}
            <code>DEV_ADMIN_ENABLED</code> before deploying to production.
          </span>
        </div>
      )}
      {/* 1. OVERVIEW */}
      {investigatorTab === "overview" && (
        <>
          <div className="inv-stats-grid">
            <div className="stat">
              <span>Total Lost Items</span>
              <b>{stats.total_lost_reports ?? 0}</b>
            </div>
            <div className="stat">
              <span>Total Found Items</span>
              <b>{stats.total_found_reports ?? 0}</b>
            </div>
            <div className="stat">
              <span>Pending Investigations</span>
              <b>{stats.pending_investigations ?? 0}</b>
            </div>
            <div className="stat">
              <span>Potential Matches</span>
              <b>{stats.potential_matches ?? 0}</b>
            </div>
            <div className="stat">
              <span>Verification Pending</span>
              <b>{stats.awaiting_ownership_verification ?? 0}</b>
            </div>
            <div className="stat">
              <span>Items Recovered</span>
              <b>{stats.items_recovered ?? 0}</b>
            </div>
            <div className="stat">
              <span>Awaiting Review</span>
              <b>{stats.awaiting_investigator_review ?? 0}</b>
            </div>
            <div className="stat">
              <span>Notifications Sent</span>
              <b>{stats.notifications_sent ?? 0}</b>
            </div>
          </div>

          <div className="panel-card">
            <span className="eyebrow">REAL-TIME ACTIVITY</span>
            <h2>Recent Campus Activity</h2>
            {activity.length === 0 ? (
              <p className="detail-desc">No activity recorded yet.</p>
            ) : (
              <div className="activity-feed">
                {activity.map((act, i) => (
                  <div key={i} className="activity-row">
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
      )}

      {/* 2 & 3. LOST ITEMS / FOUND ITEMS MANAGEMENT */}
      {(investigatorTab === "lost" || investigatorTab === "found") && (
        <>
          <div className="panel-card inv-filter-bar">
            <div className="search-input">
              <Search size={15} />
              <input
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder="Search title, description, reporter..."
              />
            </div>
            <input
              className="filter-input"
              value={locFilter}
              onChange={(e) => setLocFilter(e.target.value)}
              placeholder="Filter location..."
            />
            <select value={catFilter} onChange={(e) => setCatFilter(e.target.value)}>
              <option value="all">All categories</option>
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="all">All statuses</option>
              {(investigatorTab === "lost" ? LOST_STATUS_OPTIONS : FOUND_STATUS_OPTIONS).map(
                (opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                )
              )}
            </select>
          </div>

          <div className="inv-item-list">
            {(investigatorTab === "lost" ? filteredLost : filteredFound).map((item) => (
              <div key={item.id} className="panel-card inv-item-card">
                <img src={item.image_url} alt={item.title} className="inv-item-img" />
                <div className="inv-item-body">
                  <div className="inv-item-top">
                    <span className="eyebrow">
                      ITEM ID: {item.id.slice(0, 8)} · {item.category}
                    </span>
                    <span className={`status-pill ${item.status}`}>{item.status_label}</span>
                  </div>
                  <h3>{item.title}</h3>
                  <p className="detail-desc">{item.description}</p>
                  <div className="inv-meta-grid">
                    <span>
                      <b>Location:</b> {item.location}
                    </span>
                    <span>
                      <b>Reported:</b> {formatDateTime(item.reported_at)}
                    </span>
                    <span>
                      <b>Reporter:</b> {item.reporter_name || "Anonymous"} (
                      {item.reporter_email || "No email"}
                      {item.reporter_phone ? ` / ${item.reporter_phone}` : ""})
                    </span>
                    <span>
                      <b>Channel / Consent:</b> {item.preferred_channel || "email"} ·{" "}
                      {item.contact_consent ? "Consented" : "No consent"}
                    </span>
                  </div>
                  <div className="inv-item-actions">
                    {item.status !== "recovered" && (
                      <select
                        value={item.workflow_status}
                        disabled={investigatorBusy}
                        onChange={(e) => updateInvestigatorStatus(item.id, e.target.value)}
                      >
                        {(investigatorTab === "lost"
                          ? LOST_STATUS_OPTIONS
                          : FOUND_STATUS_OPTIONS
                        ).map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            Status: {opt.label}
                          </option>
                        ))}
                      </select>
                    )}
                    {investigatorTab === "lost" ? (
                      <button
                        className="primary"
                        onClick={() => {
                          setSelectedCandidate(null);
                          loadInvestigatorMatches(item);
                          setInvestigatorTab("investigation");
                        }}
                      >
                        <Sparkles size={14} /> Run Investigation
                      </button>
                    ) : (
                      <button
                        className="secondary"
                        onClick={() => setInvestigatorTab("reviews")}
                      >
                        Review Matching Lost Reports
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
            {(investigatorTab === "lost" ? filteredLost : filteredFound).length === 0 && (
              <div className="empty">
                <b>No reports match the selected filters</b>
              </div>
            )}
          </div>
        </>
      )}

      {/* 4. INVESTIGATION RESULTS (EXCLUSIVE TO INVESTIGATORS) */}
      {investigatorTab === "investigation" && (
        <>
          <div className="panel-card selector-bar">
            <div>
              <span className="eyebrow">SELECT LOST REPORT</span>
              <h3>Run or Inspect Investigation</h3>
            </div>
            <div className="selector-controls">
              <select
                value={selectedLost?.id || ""}
                onChange={(e) => {
                  const chosen = investigatorItems.find(
                    (x) => x.item_type === "lost" && x.id === e.target.value
                  );
                  if (chosen) {
                    setSelectedCandidate(null);
                    loadInvestigatorMatches(chosen);
                  }
                }}
              >
                <option value="" disabled>
                  Select a lost report...
                </option>
                {investigatorItems
                  .filter((x) => x.item_type === "lost")
                  .map((l) => (
                    <option key={l.id} value={l.id}>
                      {l.title} ({l.location} · {l.status_label})
                    </option>
                  ))}
              </select>
              {selectedLost && (
                <button
                  type="button"
                  className="secondary"
                  disabled={investigatorBusy}
                  onClick={() => {
                    setSelectedCandidate(null);
                    loadInvestigatorMatches(selectedLost);
                  }}
                >
                  <RotateCw size={14} className={investigatorBusy ? "spin" : ""} /> Rerun
                  Investigation
                </button>
              )}
            </div>
          </div>

          {!investigatorData ? (
            <div className="empty">
              <Sparkles size={30} />
              <b>Select a lost item above to run investigation matching</b>
              <span>
                You can also inspect all discovered candidate pairs in Match Review.
              </span>
            </div>
          ) : (
            <>
              <div className="panel-card">
                <div className="section-head">
                  <div>
                    <span className="eyebrow">RANKED CANDIDATES</span>
                    <h2>
                      {(investigatorData.matches || []).length} candidate(s) ·{" "}
                      {investigatorData.total_evaluated} evaluated
                    </h2>
                  </div>
                </div>

                {(investigatorData.matches || []).length > 0 ? (
                  <>
                    <div className="investigator-cand-list">
                      {investigatorData.matches.map((c) => {
                        const active =
                          (selectedCandidate || investigatorData.matches[0])?.item.id === c.item.id;
                        return (
                          <button
                            key={c.item.id}
                            className={`investigator-cand-row ${active ? "chosen" : ""}`}
                            onClick={() => setSelectedCandidate(c)}
                          >
                            <img src={c.item.image_url} alt={c.item.title} />
                            <div className="investigator-cand-info">
                              <b>{c.item.title}</b>
                              <small>
                                {c.confidence_band} · {c.item.status_label || c.item.status} ·{" "}
                                {c.item.location} ·{" "}
                                <ColorChip
                                  rgb={c.item.dominant_color}
                                  label={`RGB(${(c.item.dominant_color || []).join(",")})`}
                                />
                              </small>
                            </div>
                            <strong>{c.score}/100</strong>
                          </button>
                        );
                      })}
                    </div>
                    {(selectedCandidate || investigatorData.matches[0]) && (() => {
                      const cand = selectedCandidate || investigatorData.matches[0];
                      const approveKey = `${selectedLost.id}:${cand.item.id}:approved`;
                      const isApproving = pendingReviewKey === approveKey;
                      return (
                        <>
                          <EvidenceBreakdown match={cand} />
                          <div className="review-actions-bar">
                            <button
                              className="primary"
                              disabled={investigatorBusy || Boolean(pendingReviewKey)}
                              onClick={() =>
                                decideMatchReview(selectedLost.id, cand.item.id, "approved")
                              }
                            >
                              {isApproving ? (
                                <>
                                  <Loader2 size={15} className="spin" /> Approving...
                                </>
                              ) : (
                                <>
                                  <CheckCircle2 size={15} /> Approve Match
                                </>
                              )}
                            </button>
                            <button
                              className="secondary"
                              disabled={investigatorBusy || Boolean(pendingReviewKey)}
                              onClick={() =>
                                setReviewModalState({
                                  mode: "needs_review",
                                  lostId: selectedLost.id,
                                  foundId: cand.item.id,
                                  lostTitle: selectedLost.title,
                                  foundTitle: cand.item.title,
                                  notes: "",
                                })
                              }
                            >
                              Request Additional Review
                            </button>
                            <button
                              className="secondary danger-btn"
                              disabled={investigatorBusy || Boolean(pendingReviewKey)}
                              onClick={() =>
                                setReviewModalState({
                                  mode: "reject",
                                  lostId: selectedLost.id,
                                  foundId: cand.item.id,
                                  lostTitle: selectedLost.title,
                                  foundTitle: cand.item.title,
                                })
                              }
                            >
                              <XCircle size={15} /> Reject Match
                            </button>
                          </div>
                        </>
                      );
                    })()}
                  </>
                ) : (
                  <div className="empty compact">
                    <b>No active found items to evaluate</b>
                  </div>
                )}
              </div>
            </>
          )}
        </>
      )}

      {/* 5. MATCH REVIEW & COMMUNICATION */}
      {investigatorTab === "reviews" && (
        <div className="review-queue">
          {activeReviews.length === 0 ? (
            <div className="empty">
              <b>No pending or active match pairs to review</b>
              <span>
                Candidate pairs appear once matching lost &amp; found items are submitted.
              </span>
            </div>
          ) : (
            activeReviews.map((pair) => {
              const approveKey = `${pair.lost_item.id}:${pair.found_item.id}:approved`;
              const isApproving = pendingReviewKey === approveKey;
              const isBusyPair = Boolean(pendingReviewKey) || investigatorBusy;

              return (
                <div key={pair.match_id} className="panel-card review-pair-card">
                  <div className="review-pair-head">
                    <div>
                      <div className="match-review-meta">
                        <span className="category-chip">
                          <Tag size={11} style={{ marginRight: 4 }} />
                          {pair.lost_item.category || pair.found_item.category}
                        </span>
                        <span className="score-pill">
                          Match Score: {Math.round(pair.score)}/100
                        </span>
                      </div>
                      <h3>
                        {pair.lost_item.title} ↔ {pair.found_item.title}
                      </h3>
                    </div>
                    <span className={`review-badge ${pair.review_status}`}>
                      {formatReviewBadge(pair.review_status)}
                    </span>
                  </div>

                  <div className="match-summary-box">
                    <span className="eyebrow">MATCH SUMMARY</span>
                    <p>{pair.human_explanation || pair.explanation}</p>
                    {pair.notes && (
                      <div className="review-reason-note">
                        <strong>Review Note:</strong> {pair.notes}
                      </div>
                    )}
                  </div>

                  <div className="compare-grid">
                    <div className="party-card">
                      <span className="eyebrow">LOST ITEM &amp; REPORTER</span>
                      <div className="party-row">
                        <img src={pair.lost_item.image_url} alt={pair.lost_item.title} />
                        <div>
                          <b>{pair.lost_item.title}</b>
                          <p>{pair.lost_item.description}</p>
                          <div className="item-meta-pills">
                            <span>
                              <Tag size={11} /> {pair.lost_item.category}
                            </span>
                            <span>
                              <MapPin size={11} /> {pair.lost_item.location}
                            </span>
                            <span>
                              <Calendar size={11} /> Reported:{" "}
                              {formatDateTime(pair.lost_item.reported_at)}
                            </span>
                          </div>
                          <div className="reporter-contact-box">
                            <b>Reporter: {pair.lost_item.reporter_name || "Not provided"}</b>
                            <span>Email: {pair.lost_item.reporter_email || "—"}</span>
                            <span>WhatsApp: {pair.lost_item.reporter_phone || "—"}</span>
                            <span>
                              Preferred: {pair.lost_item.preferred_channel || "email"} · Consent:{" "}
                              {pair.lost_item.contact_consent ? "Yes" : "No"}
                            </span>
                          </div>
                        </div>
                      </div>
                    </div>

                    <div className="party-card">
                      <span className="eyebrow">FOUND ITEM &amp; REPORTER</span>
                      <div className="party-row">
                        <img src={pair.found_item.image_url} alt={pair.found_item.title} />
                        <div>
                          <b>{pair.found_item.title}</b>
                          <p>{pair.found_item.description}</p>
                          <div className="item-meta-pills">
                            <span>
                              <Tag size={11} /> {pair.found_item.category}
                            </span>
                            <span>
                              <MapPin size={11} /> {pair.found_item.location}
                            </span>
                            <span>
                              <Calendar size={11} /> Reported:{" "}
                              {formatDateTime(pair.found_item.reported_at)}
                            </span>
                          </div>
                          <div className="reporter-contact-box">
                            <b>Reporter: {pair.found_item.reporter_name || "Not provided"}</b>
                            <span>Email: {pair.found_item.reporter_email || "—"}</span>
                            <span>WhatsApp: {pair.found_item.reporter_phone || "—"}</span>
                            <span>
                              Preferred: {pair.found_item.preferred_channel || "email"} · Consent:{" "}
                              {pair.found_item.contact_consent ? "Yes" : "No"}
                            </span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="review-actions-bar">
                    <button
                      className="primary"
                      disabled={isBusyPair}
                      onClick={() =>
                        decideMatchReview(pair.lost_item.id, pair.found_item.id, "approved")
                      }
                    >
                      {isApproving ? (
                        <>
                          <Loader2 size={15} className="spin" /> Approving...
                        </>
                      ) : (
                        <>
                          <CheckCircle2 size={15} /> Approve Match
                        </>
                      )}
                    </button>
                    <button
                      className="secondary"
                      disabled={isBusyPair}
                      onClick={() =>
                        setReviewModalState({
                          mode: "needs_review",
                          lostId: pair.lost_item.id,
                          foundId: pair.found_item.id,
                          lostTitle: pair.lost_item.title,
                          foundTitle: pair.found_item.title,
                          notes: pair.notes || "",
                        })
                      }
                    >
                      Request Additional Review
                    </button>
                    <button
                      className="secondary danger-btn"
                      disabled={isBusyPair}
                      onClick={() =>
                        setReviewModalState({
                          mode: "reject",
                          lostId: pair.lost_item.id,
                          foundId: pair.found_item.id,
                          lostTitle: pair.lost_item.title,
                          foundTitle: pair.found_item.title,
                        })
                      }
                    >
                      <XCircle size={15} /> Reject Match
                    </button>
                  </div>

                  {pair.review_status === "approved" && (
                    <div className="comm-actions-bar">
                      <span className="eyebrow">CONTACT BOTH PARTIES (CONFIRMATION REQUIRED)</span>
                      <div className="comm-btns">
                        <button
                          className="secondary"
                          onClick={() =>
                            setComposerState({ pair, channel: "email", target: "both" })
                          }
                        >
                          <Mail size={14} /> Send Email
                        </button>
                        <button
                          className="secondary"
                          onClick={() =>
                            setComposerState({ pair, channel: "whatsapp", target: "both" })
                          }
                        >
                          <MessageSquare size={14} /> Send WhatsApp
                        </button>
                        <button
                          className="primary"
                          onClick={() =>
                            setComposerState({ pair, channel: "email", target: "both" })
                          }
                        >
                          <Send size={14} /> Notify Both Parties
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      )}

      {/* 7. VERIFICATION REVIEW + NOTIFICATION TRACKING */}
      {investigatorTab === "verification" && (
        <>
          <div className="panel-card" style={{ marginBottom: 16 }}>
            <span className="eyebrow">OWNERSHIP VERIFICATION MONITORING</span>
            <h2>Verification Cases (Private Clues Protected)</h2>
            {investigatorReviews.filter((r) => r.review_status === "approved").length === 0 ? (
              <p className="detail-desc">No approved matches awaiting verification yet.</p>
            ) : (
              <div className="handover-list">
                {investigatorReviews
                  .filter((r) => r.review_status === "approved")
                  .map((pair) => (
                    <div key={pair.match_id} className="handover-row">
                      <div>
                        <b>
                          {pair.lost_item.title} ↔ {pair.found_item.title}
                        </b>
                        <small>
                          Lost Reporter: {pair.lost_item.reporter_name || "Student"} · Found
                          Reporter: {pair.found_item.reporter_name || "Finder"}
                        </small>
                        <small>
                          Verification State:{" "}
                          <strong>{pair.verification_status.toUpperCase()}</strong> · Notifications
                          Sent: {pair.notifications_count}
                        </small>
                      </div>
                      <span className={`review-badge ${pair.verification_status === "verified" ? "approved" : "further_review"}`}>
                        {pair.verification_status}
                      </span>
                    </div>
                  ))}
              </div>
            )}
          </div>

          <div className="panel-card">
            <span className="eyebrow">COMMUNICATION TRACKING</span>
            <h2>Email &amp; WhatsApp Delivery History</h2>
            {investigatorNotifications.length === 0 ? (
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
                    {investigatorNotifications.map((n) => (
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
      )}

      {/* 8. RECOVERY & AUDIT */}
      {investigatorTab === "recovery" && (
        <>
          <div className="panel-card" style={{ marginBottom: 16 }}>
            <span className="eyebrow">PENDING HANDOVERS</span>
            <h2>Coordinate Physical Handover</h2>
            {(investigatorRecovery?.pending_handovers || []).length === 0 ? (
              <p className="detail-desc">No pending handovers right now.</p>
            ) : (
              <div className="handover-list">
                {investigatorRecovery.pending_handovers.map((h) => {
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
                            setHandoverNotes((s) => ({
                              ...s,
                              [h.match_id]: e.target.value,
                            }))
                          }
                          placeholder="Student ID / desk handover notes"
                        />
                        <button
                          className="recover-btn"
                          disabled={!isVerified || investigatorBusy}
                          onClick={() =>
                            coordinateHandover(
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
            <span className="eyebrow">RECOVERED ITEMS</span>
            <h2>Completed Recoveries ({(investigatorRecovery?.recovered_items || []).length})</h2>
            {(investigatorRecovery?.recovered_items || []).length === 0 ? (
              <p className="detail-desc">No items marked recovered yet.</p>
            ) : (
              <div className="activity-feed">
                {investigatorRecovery.recovered_items.map((item) => (
                  <div key={item.id} className="activity-row">
                    <div>
                      <b>
                        {item.item_type.toUpperCase()}: {item.title}
                      </b>
                      <small>
                        {item.location} · Category: {item.category} · Status: {item.status_label}
                      </small>
                    </div>
                    <span className="act-time">
                      {formatDateTime(item.recovered_at || item.updated_at || item.created_at)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}

      {/* 9. ADMIN ONLY: USER MANAGEMENT */}
      {investigatorTab === "users" && isAdmin && (
        <div className="panel-card users-panel">
          <div className="users-header-row">
            <div className="roster-head">
              <Users size={19} />
              <div>
                <span className="eyebrow">ADMINISTRATION</span>
                <h2 style={{ margin: "2px 0 0" }}>User &amp; Role Management</h2>
              </div>
            </div>
            <span className="users-count-pill">
              {adminUsers.length} Registered {adminUsers.length === 1 ? "User" : "Users"}
            </span>
          </div>
          <p className="detail-desc">
            Manage campus member permissions across Student, Investigator, and Administrator roles.
            Role changes persist directly to Supabase Auth and database profiles.
          </p>

          {adminUsers.length === 0 ? (
            <div className="empty compact" style={{ marginTop: 14 }}>
              <Users size={28} />
              <b>No campus users found</b>
              <span>Registered students and staff accounts will appear here once created.</span>
            </div>
          ) : (
            <div className="users-table-wrap">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>User</th>
                    <th>Contact</th>
                    <th>Institution</th>
                    <th>Current Role</th>
                    <th>Assign Role</th>
                  </tr>
                </thead>
                <tbody>
                  {adminUsers.map((u) => {
                    const isSavingRow = pendingRoleUserId === u.user_id;
                    const roleClass = u.role || "student";
                    return (
                      <tr key={u.user_id}>
                        <td>
                          <div className="user-cell">
                            <span className={`user-avatar ${roleClass}`}>
                              {getUserInitials(u.full_name, u.email)}
                            </span>
                            <div className="user-name-wrap">
                              <b>{u.full_name || "Campus Member"}</b>
                              <small>
                                {u.email_confirmed ? "Verified account" : "Pending verification"}
                              </small>
                            </div>
                          </div>
                        </td>
                        <td>
                          <div className="contact-cell">
                            <span className="contact-line">
                              <Mail size={13} /> {u.email || "No email"}
                            </span>
                            <span className={`contact-line ${u.phone_whatsapp ? "" : "muted"}`}>
                              <Phone size={13} /> {u.phone_whatsapp || "No phone"}
                            </span>
                          </div>
                        </td>
                        <td>
                          <span className="contact-line">
                            <Building2 size={13} /> {u.institution || "Not specified"}
                          </span>
                        </td>
                        <td>
                          <span className={`role-badge ${roleClass}`}>
                            {u.role === "admin" && <ShieldCheck size={12} />}
                            {u.role}
                          </span>
                        </td>
                        <td>
                          <div className="role-action-wrap">
                            <select
                              className="role-select"
                              aria-label={`Assign role for ${u.full_name || u.email}`}
                              value={u.role}
                              disabled={Boolean(pendingRoleUserId) || investigatorBusy}
                              onChange={(e) => changeUserRole(u.user_id, e.target.value)}
                            >
                              <option value="student">Student</option>
                              <option value="investigator">Investigator</option>
                              <option value="admin">Admin</option>
                            </select>
                            {isSavingRow && <Loader2 size={15} className="spin" />}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* 10. ADMIN ONLY: SETTINGS */}
      {investigatorTab === "settings" && isAdmin && (
        <div className="panel-card">
          <span className="eyebrow">ADMINISTRATION</span>
          <h2>Backend Integration Status</h2>
          <div className="inv-meta-grid" style={{ marginTop: 14 }}>
            <span>
              <b>Supabase Connected:</b>{" "}
              {adminSettings?.supabase_configured ? "Configured" : "Missing"}
            </span>
            <span>
              <b>Key Mode:</b> {adminSettings?.key_mode || "—"}
            </span>
            <span>
              <b>Email Provider (SMTP/Resend):</b>{" "}
              {adminSettings?.email_configured ? "Configured" : "Not configured"}
            </span>
            <span>
              <b>WhatsApp Provider (Cloud/Twilio):</b>{" "}
              {adminSettings?.whatsapp_configured ? "Configured" : "Not configured"}
            </span>
            <span>
              <b>Storage Bucket:</b> {adminSettings?.bucket || "items"}
            </span>
            <span>
              <b>Sentence Transformers:</b>{" "}
              {adminSettings?.sentence_transformers_enabled ? "Enabled" : "TF-IDF Hybrid"}
            </span>
          </div>
        </div>
      )}

      {composerState && (
        <NotificationComposerModal
          pair={composerState.pair}
          initialChannel={composerState.channel}
          initialTarget={composerState.target}
          onPreview={previewNotifications}
          onSend={dispatchNotifications}
          onClose={() => setComposerState(null)}
          busy={investigatorBusy}
        />
      )}
      {reviewModalState && (
        <MatchActionModal
          state={reviewModalState}
          busy={Boolean(pendingReviewKey) || investigatorBusy}
          onConfirm={({ lostItemId, foundItemId, decision, notes }) =>
            decideMatchReview(lostItemId, foundItemId, decision, notes)
          }
          onClose={() => setReviewModalState(null)}
        />
      )}
    </section>
  );
}
