import { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Clock3,
  FolderSearch,
  HelpCircle,
  Loader2,
  Mail,
  MapPin,
  MessageSquare,
  PackageCheck,
  RotateCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { useDetective } from "../context/DetectiveContext";
import { formatDateTime } from "../utils/formatters";

const VERIFY_LABELS = {
  not_started: "Verification Pending",
  pending: "Verification Pending",
  verified: "Ownership Verified",
  inconclusive: "More Details Needed",
  failed: "Details Did Not Match",
};

export function StudentMatches() {
  const {
    myItems,
    studentMatches,
    loadingData,
    error,
    busy,
    openReportPage,
    refreshActiveWorkspace,
    verifyStudentClaim,
    confirmStudentRecovery,
    setPage,
  } = useDetective();

  const [answers, setAnswers] = useState({});
  const [verifyResults, setVerifyResults] = useState({});

  useEffect(() => {
    refreshActiveWorkspace();
    // Refresh student lost reports & approved matches whenever opening this page
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const activeLostReports = myItems.filter(
    (item) => item.item_type === "lost" && item.status !== "recovered"
  );

  async function handleVerify(e, match) {
    e.preventDefault();
    const ans = (answers[match.match_id] || "").trim();
    if (ans.length < 2) return;
    const res = await verifyStudentClaim({
      lostItemId: match.lost_item.id,
      foundItemId: match.found_item.id,
      answer: ans,
    });
    setVerifyResults((prev) => ({ ...prev, [match.match_id]: res }));
  }

  return (
    <section>
      <div className="panel-card section-banner">
        <div>
          <span className="eyebrow">APPROVED MATCHES ONLY</span>
          <h2>My Potential Matches</h2>
          <p>
            Potential matches approved by our campus investigation team appear below. Complete
            ownership verification before collecting your item.
          </p>
        </div>
      </div>

      {loadingData && studentMatches.length === 0 && activeLostReports.length === 0 ? (
        <div className="empty">
          <Loader2 size={30} className="spin" />
          <b>Checking your lost reports and potential matches...</b>
          <span>Fetching your reports securely from the campus database.</span>
        </div>
      ) : error && studentMatches.length === 0 && activeLostReports.length === 0 ? (
        <div className="empty">
          <AlertCircle size={30} />
          <b>Unable to load potential matches</b>
          <span>{error}</span>
          <button type="button" className="secondary" onClick={refreshActiveWorkspace}>
            <RotateCw size={14} /> Try Again
          </button>
        </div>
      ) : studentMatches.length === 0 && activeLostReports.length === 0 ? (
        <div className="empty">
          <FolderSearch size={30} />
          <b>No Lost Reports Found</b>
          <span>
            You haven&apos;t reported any lost items yet. Once you submit a lost-item report, our
            campus recovery system can search for potential matches.
          </span>
          <button className="primary" onClick={() => openReportPage("lost")}>
            Report Lost Item
          </button>
        </div>
      ) : studentMatches.length === 0 ? (
        <div className="empty">
          <Sparkles size={30} />
          <b>No approved potential matches yet</b>
          <span>
            Once a campus investigator reviews and approves a potential match for one of your lost
            reports, it will appear here.
          </span>
          <button className="primary" onClick={() => setPage("lost-items")}>
            View My Lost Reports
          </button>
        </div>
      ) : (
        <div className="student-matches-stack">
          {studentMatches.map((m) => {
            const vRes = verifyResults[m.match_id];
            const effectiveStatus = vRes?.state || m.verification_status || "not_started";
            const isVerified = effectiveStatus === "verified";
            const isRecovered = m.found_item.status === "recovered";
            const finder = m.finder_contact || {};

            return (
              <div key={m.match_id} className="panel-card student-approved-card">
                <div className="review-pair-head">
                  <div>
                    <span className="eyebrow">APPROVED POTENTIAL MATCH</span>
                    <h3>
                      Your Lost &ldquo;{m.lost_item.title}&rdquo; ↔ Found &ldquo;
                      {m.found_item.title}&rdquo;
                    </h3>
                  </div>
                  <span className={`status-chip ${isVerified ? "ok" : ""}`}>
                    {isRecovered
                      ? "Recovered"
                      : VERIFY_LABELS[effectiveStatus] || "Verification Pending"}
                  </span>
                </div>

                <div className="compare-grid">
                  <div className="party-card">
                    <span className="eyebrow">YOUR LOST ITEM</span>
                    <img
                      className="detail-image"
                      src={m.lost_item.image_url}
                      alt={m.lost_item.title}
                    />
                    <h4>{m.lost_item.title}</h4>
                    <p className="detail-desc">{m.lost_item.description}</p>
                    <div className="meta">
                      <span>
                        <MapPin size={13} /> Lost near {m.lost_item.location}
                      </span>
                      <span>
                        <Clock3 size={13} /> Reported on {formatDateTime(m.lost_item.reported_at)}
                      </span>
                    </div>
                  </div>

                  <div className="party-card">
                    <span className="eyebrow">MATCHING FOUND ITEM</span>
                    <img
                      className="detail-image"
                      src={m.found_item.image_url}
                      alt={m.found_item.title}
                    />
                    <h4>{m.found_item.title}</h4>
                    <p className="detail-desc">{m.found_item.description}</p>
                    <div className="meta">
                      <span>
                        <MapPin size={13} /> Found near {m.found_item.location}
                      </span>
                      <span>
                        <Clock3 size={13} /> Reported on {formatDateTime(m.found_item.reported_at)}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="why-match-inline">
                  <h4>Why we think this item matches</h4>
                  <ul className="why-list">
                    {(m.why_it_matches || []).map((reason, idx) => (
                      <li key={idx}>
                        <CheckCircle2 size={16} />
                        <span>{reason}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Permitted Finder Contact Details */}
                <div className="finder-contact-card">
                  <div className="finder-contact-head">
                    <UserCheck size={17} />
                    <b>Permitted Finder Contact Information</b>
                  </div>
                  {finder.contact_shared ? (
                    <div className="finder-contact-body">
                      <span>
                        <strong>Finder:</strong> {finder.finder_name}
                      </span>
                      <div className="finder-contact-actions">
                        {finder.finder_email && (
                          <a className="secondary" href={`mailto:${finder.finder_email}`}>
                            <Mail size={14} /> Email {finder.finder_email}
                          </a>
                        )}
                        {finder.finder_phone && (
                          <a
                            className="secondary"
                            href={`https://wa.me/${finder.finder_phone.replace(/[^0-9]/g, "")}`}
                            target="_blank"
                            rel="noreferrer"
                          >
                            <MessageSquare size={14} /> WhatsApp {finder.finder_phone}
                          </a>
                        )}
                      </div>
                    </div>
                  ) : (
                    <p className="detail-desc" style={{ margin: "6px 0 0" }}>
                      <strong>{finder.finder_name || "Campus Finder"}:</strong>{" "}
                      {finder.note ||
                        "Contact details withheld per finder privacy preference. Coordinate pickup via the campus desk."}
                    </p>
                  )}
                </div>

                <div className="disclaimer-box">
                  <AlertCircle size={16} />
                  <span>{m.disclaimer}</span>
                </div>

                {/* Ownership Verification & Recovery */}
                {!isRecovered ? (
                  <div className="student-verify-box">
                    <div className="challenge-box">
                      <b>
                        <HelpCircle size={15} /> Ownership Verification Question
                      </b>
                      <p>{m.challenge_prompt}</p>
                    </div>

                    {!isVerified && (
                      <form onSubmit={(e) => handleVerify(e, m)} className="report-form">
                        <label>
                          Describe the private identifying detail
                          <input
                            required
                            minLength={2}
                            value={answers[m.match_id] || ""}
                            onChange={(e) =>
                              setAnswers((prev) => ({
                                ...prev,
                                [m.match_id]: e.target.value,
                              }))
                            }
                            placeholder="Enter the detail recorded by the finder..."
                          />
                        </label>
                        <button
                          className="primary"
                          disabled={busy || !(answers[m.match_id] || "").trim()}
                        >
                          <ShieldCheck size={15} />
                          {busy ? "Checking..." : "Verify Ownership"}
                        </button>
                      </form>
                    )}

                    {(vRes || isVerified) && (
                      <div className={`verify-banner ${effectiveStatus}`}>
                        <div className="verify-banner-head">
                          {isVerified ? <CheckCircle2 size={18} /> : <AlertCircle size={18} />}
                          <div>
                            <b>{VERIFY_LABELS[effectiveStatus] || "Verification Result"}</b>
                            <p>
                              {vRes?.message ||
                                "Ownership verified! Coordinate handover at the campus desk."}
                            </p>
                          </div>
                        </div>
                        {vRes?.requires_supervised_handover && (
                          <div className="handover-warning">
                            <ShieldAlert size={15} />
                            <span>{vRes.handover_protocol}</span>
                          </div>
                        )}
                        {isVerified && (
                          <button
                            className="recover-btn"
                            disabled={busy}
                            onClick={() =>
                              confirmStudentRecovery({
                                foundItemId: m.found_item.id,
                                lostItemId: m.lost_item.id,
                              })
                            }
                          >
                            <PackageCheck size={16} /> Confirm Item Received &amp; Mark Recovered
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="recovered-pill" style={{ marginTop: 12 }}>
                    <CheckCircle2 size={15} /> Item Recovered &amp; Closed
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
