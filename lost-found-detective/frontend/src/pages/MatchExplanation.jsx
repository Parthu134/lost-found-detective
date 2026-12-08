import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Clock3,
  MapPin,
  Sparkles,
} from "lucide-react";
import { useInvestigation } from "../hooks/useInvestigation";
import { formatDateTime } from "../utils/formatters";

export function MatchExplanation() {
  const { selectedLost, selectedMatch, setInvestigationStage } = useInvestigation();

  if (!selectedLost || !selectedMatch) return null;

  const reasons = selectedMatch.why_it_matches || [];

  return (
    <section>
      <div className="step-nav">
        <button
          className="secondary"
          onClick={() => setInvestigationStage("matches")}
        >
          <ArrowLeft size={14} /> Back to Potential Matches
        </button>
      </div>

      <div className="match-hero-banner">
        <div className="match-hero-icon">
          <Sparkles size={20} />
        </div>
        <div>
          <span className="eyebrow">STAGE 2 · MATCH DETAILS</span>
          <h2>Possible Match Found!</h2>
          <p>Review both reports below to see if this found item belongs to you.</p>
        </div>
      </div>

      <div className="compare-grid">
        <div className="panel-card">
          <span className="eyebrow">LOST ITEM</span>
          <h3>{selectedLost.title}</h3>
          <span className="category-pill">{selectedLost.category}</span>
          <img
            className="detail-image"
            src={selectedLost.image_url}
            alt={selectedLost.title}
          />
          <p className="detail-desc">{selectedLost.description}</p>
          <div className="meta">
            <span>
              <MapPin size={14} /> Reported location: {selectedLost.location}
            </span>
            <span>
              <Clock3 size={14} /> Date reported: {formatDateTime(selectedLost.reported_at)}
            </span>
          </div>
        </div>

        <div className="panel-card">
          <span className="eyebrow">FOUND ITEM</span>
          <h3>{selectedMatch.item.title}</h3>
          <span className="category-pill">{selectedMatch.item.category}</span>
          <img
            className="detail-image"
            src={selectedMatch.item.image_url}
            alt={selectedMatch.item.title}
          />
          <p className="detail-desc">{selectedMatch.item.description}</p>
          <div className="meta">
            <span>
              <MapPin size={14} /> Found location: {selectedMatch.item.location}
            </span>
            <span>
              <Clock3 size={14} /> Date reported: {formatDateTime(selectedMatch.item.reported_at)}
            </span>
          </div>
        </div>
      </div>

      <div className="panel-card why-match-panel">
        <span className="eyebrow">MATCHING SUMMARY</span>
        <h2>Why we think this item matches</h2>
        <ul className="why-list">
          {reasons.map((reason, idx) => (
            <li key={idx}>
              <CheckCircle2 size={17} />
              <span>{reason}</span>
            </li>
          ))}
        </ul>

        <div className="disclaimer-box">
          <AlertCircle size={16} />
          <span>
            {selectedMatch.disclaimer ||
              "This is an AI-generated potential match. It does not confirm ownership. Please complete ownership verification before collecting the item."}
          </span>
        </div>

        <div className="why-actions">
          <button
            className="primary full"
            onClick={() => setInvestigationStage("verify")}
          >
            Proceed to Ownership Verification <ArrowRight size={16} />
          </button>
        </div>
      </div>
    </section>
  );
}
