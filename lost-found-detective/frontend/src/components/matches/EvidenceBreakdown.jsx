import { AlertCircle } from "lucide-react";

export function EvidenceBreakdown({ match }) {
  if (!match) return null;

  return (
    <div className="panel-card explanation-panel">
      <div className="score-header">
        <div>
          <span className="eyebrow">MATCH EVIDENCE BREAKDOWN</span>
          <h2>{match.confidence_band}</h2>
          <p>{match.explanation}</p>
        </div>
        <div className="big-score-box">
          <div className="big-score">
            {match.score}
            <small>/100</small>
          </div>
          <span className="disclaimer-chip">Not proof of ownership</span>
        </div>
      </div>

      <div className="evidence-grid">
        {match.reasons.map((r) => (
          <div className="evidence-card" key={r.label}>
            <div className="evidence-top">
              <span>{r.label}</span>
              <b>{r.score}%</b>
            </div>
            <div className="scorebar">
              <i style={{ width: `${r.score}%` }} />
            </div>
            <small>
              Weight: {r.weight}% · {r.detail}
            </small>
          </div>
        ))}
      </div>

      <div className="disclaimer-box">
        <AlertCircle size={16} />
        <span>{match.disclaimer}</span>
      </div>
    </div>
  );
}
