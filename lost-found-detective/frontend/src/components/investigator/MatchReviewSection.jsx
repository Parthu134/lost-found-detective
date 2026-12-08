import {
  Calendar,
  CheckCircle2,
  Loader2,
  Mail,
  MapPin,
  MessageSquare,
  Send,
  Tag,
  XCircle,
} from "lucide-react";
import { formatDateTime } from "../../utils/formatters";

function formatReviewBadge(status) {
  if (status === "approved") return "APPROVED";
  if (status === "further_review") return "NEEDS_REVIEW";
  if (status === "rejected") return "REJECTED";
  return "PENDING REVIEW";
}

function ReporterPartyCard({ label, item }) {
  return (
    <div className="party-card">
      <span className="eyebrow">{label}</span>
      <div className="party-row">
        <img src={item.image_url} alt={item.title} />
        <div>
          <b>{item.title}</b>
          <p>{item.description}</p>
          <div className="item-meta-pills">
            <span>
              <Tag size={11} /> {item.category}
            </span>
            <span>
              <MapPin size={11} /> {item.location}
            </span>
            <span>
              <Calendar size={11} /> Reported: {formatDateTime(item.reported_at)}
            </span>
          </div>
          <div className="reporter-contact-box">
            <b>Reporter: {item.reporter_name || "Not provided"}</b>
            <span>Email: {item.reporter_email || "—"}</span>
            <span>WhatsApp: {item.reporter_phone || "—"}</span>
            <span>
              Preferred: {item.preferred_channel || "email"} · Consent:{" "}
              {item.contact_consent ? "Yes" : "No"}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export function MatchReviewSection({
  reviews,
  busy,
  pendingReviewKey,
  onApprove,
  onOpenActionModal,
  onOpenComposer,
}) {
  if (reviews.length === 0) {
    return (
      <div className="review-queue">
        <div className="empty">
          <b>No pending or active match pairs to review</b>
          <span>Candidate pairs appear once matching lost &amp; found items are submitted.</span>
        </div>
      </div>
    );
  }

  return (
    <div className="review-queue">
      {reviews.map((pair) => {
        const approveKey = `${pair.lost_item.id}:${pair.found_item.id}:approved`;
        const isApproving = pendingReviewKey === approveKey;
        const isBusyPair = Boolean(pendingReviewKey) || busy;

        return (
          <div key={pair.match_id} className="panel-card review-pair-card">
            <div className="review-pair-head">
              <div>
                <div className="match-review-meta">
                  <span className="category-chip">
                    <Tag size={11} style={{ marginRight: 4 }} />
                    {pair.lost_item.category || pair.found_item.category}
                  </span>
                  <span className="score-pill">Match Score: {Math.round(pair.score)}/100</span>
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
              <ReporterPartyCard label="LOST ITEM & REPORTER" item={pair.lost_item} />
              <ReporterPartyCard label="FOUND ITEM & REPORTER" item={pair.found_item} />
            </div>

            <div className="review-actions-bar">
              <button
                className="primary"
                disabled={isBusyPair}
                onClick={() => onApprove(pair.lost_item.id, pair.found_item.id)}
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
                  onOpenActionModal({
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
                  onOpenActionModal({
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
                    onClick={() => onOpenComposer({ pair, channel: "email", target: "both" })}
                  >
                    <Mail size={14} /> Send Email
                  </button>
                  <button
                    className="secondary"
                    onClick={() => onOpenComposer({ pair, channel: "whatsapp", target: "both" })}
                  >
                    <MessageSquare size={14} /> Send WhatsApp
                  </button>
                  <button
                    className="primary"
                    onClick={() => onOpenComposer({ pair, channel: "email", target: "both" })}
                  >
                    <Send size={14} /> Notify Both Parties
                  </button>
                </div>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
