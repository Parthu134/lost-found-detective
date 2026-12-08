import { Search } from "lucide-react";

export function ItemFilters({
  searchQuery,
  setSearchQuery,
  typeFilter,
  setTypeFilter,
  statusFilter,
  setStatusFilter,
}) {
  return (
    <div className="toolbar">
      <div>
        <span className="eyebrow">RECENT REPORTS</span>
        <h2>Campus Activity Feed</h2>
      </div>
      <div className="filters">
        <div className="search-input">
          <Search size={15} />
          <input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search title, location, description..."
          />
        </div>
        <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
          <option value="all">All types</option>
          <option value="lost">Lost only</option>
          <option value="found">Found only</option>
        </select>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="all">All statuses</option>
          <option value="open">Open</option>
          <option value="matched">Matched</option>
          <option value="recovered">Recovered</option>
        </select>
      </div>
    </div>
  );
}
