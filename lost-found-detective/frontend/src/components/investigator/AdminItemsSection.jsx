import { useMemo, useState } from "react";
import { Search, Sparkles } from "lucide-react";
import { CATEGORIES } from "../../config/env";
import { formatDateTime } from "../../utils/formatters";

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

export function AdminItemsSection({
  itemType,
  items,
  busy,
  onUpdateStatus,
  onInspectInvestigation,
  onOpenReviews,
}) {
  const [searchQ, setSearchQ] = useState("");
  const [catFilter, setCatFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [locFilter, setLocFilter] = useState("");

  const statusOptions = itemType === "lost" ? LOST_STATUS_OPTIONS : FOUND_STATUS_OPTIONS;

  const filteredItems = useMemo(() => {
    const q = searchQ.trim().toLowerCase();
    const locNeedle = locFilter.trim().toLowerCase();
    return items
      .filter((x) => x.item_type === itemType)
      .filter((x) => (catFilter === "all" ? true : x.category === catFilter))
      .filter((x) => (statusFilter === "all" ? true : x.workflow_status === statusFilter))
      .filter((x) => (!locNeedle ? true : (x.location || "").toLowerCase().includes(locNeedle)))
      .filter((x) => {
        if (!q) return true;
        return (
          (x.title || "").toLowerCase().includes(q) ||
          (x.description || "").toLowerCase().includes(q) ||
          (x.reporter_name || "").toLowerCase().includes(q)
        );
      });
  }, [items, itemType, catFilter, statusFilter, locFilter, searchQ]);

  return (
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
          {statusOptions.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      <div className="inv-item-list">
        {filteredItems.map((item) => (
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
                    disabled={busy}
                    onChange={(e) => onUpdateStatus(item.id, e.target.value)}
                  >
                    {statusOptions.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        Status: {opt.label}
                      </option>
                    ))}
                  </select>
                )}
                {itemType === "lost" ? (
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() => onInspectInvestigation(item)}
                  >
                    <Sparkles size={14} /> Inspect Investigation
                  </button>
                ) : (
                  <button className="secondary" onClick={onOpenReviews}>
                    Review Matching Lost Reports
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}
        {filteredItems.length === 0 && (
          <div className="empty">
            <b>No reports match the selected filters</b>
          </div>
        )}
      </div>
    </>
  );
}
