import { ArrowRight, CheckCircle2, Clock3, MapPin, Sparkles } from "lucide-react";
import { formatDateTime } from "../../utils/formatters";

export function ItemCard({ item, onInvestigate }) {
  const statusLabel = item.status_label || item.status;

  return (
    <article className="item-card">
      <div className="card-image">
        <img src={item.image_url} alt={item.title} loading="lazy" />
        <span className={`tag ${item.item_type}`}>
          {item.item_type === "lost" ? "LOST" : "FOUND"}
        </span>
        <span className={`status ${item.status}`}>{statusLabel}</span>
      </div>
      <div className="card-body">
        <div className="card-top-meta">
          <span className="category">{item.category}</span>
        </div>
        <h3>{item.title}</h3>
        <p>{item.description}</p>
        <div className="meta">
          <span>
            <MapPin size={13} /> {item.location}
          </span>
          <span>
            <Clock3 size={13} /> {formatDateTime(item.reported_at)}
          </span>
        </div>
        {item.item_type === "lost" && item.status !== "recovered" && onInvestigate ? (
          <button className="match-btn" onClick={onInvestigate}>
            <Sparkles size={14} /> Check for Matches <ArrowRight size={14} />
          </button>
        ) : item.status === "recovered" ? (
          <div className="recovered-pill">
            <CheckCircle2 size={14} /> {statusLabel}
          </div>
        ) : null}
      </div>
    </article>
  );
}
