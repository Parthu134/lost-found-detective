import { ArrowRight, Clock3, MapPin } from "lucide-react";
import { formatDateTime } from "../../utils/formatters";

export function CandidateCard({ candidate, onInspect }) {
  const { item, status_label, card_summary } = candidate;

  return (
    <article className="candidate-card student-match-card">
      <div className="candidate-img-wrap">
        <img src={item.image_url} alt={item.title} loading="lazy" />
        <span className="possible-match-badge">{status_label || "Possible Match"}</span>
      </div>
      <div className="candidate-body">
        <span className="category">{item.category}</span>
        <h3>{item.title}</h3>
        <ul className="student-card-facts">
          <li>
            <MapPin size={13} /> Found near {item.location}
          </li>
          <li>
            <Clock3 size={13} /> Reported on {formatDateTime(item.reported_at)}
          </li>
        </ul>
        <p className="student-card-desc">
          {card_summary || item.description}
        </p>
        <button className="primary full" onClick={() => onInspect(candidate)}>
          View Match Details <ArrowRight size={15} />
        </button>
      </div>
    </article>
  );
}
