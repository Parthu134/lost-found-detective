import { FolderSearch } from "lucide-react";
import { ItemCard } from "../components/items/ItemCard";
import { useDetective } from "../context/DetectiveContext";

export function LostItems() {
  const { myItems, openReportPage, setPage } = useDetective();
  const myLost = myItems.filter((x) => x.item_type === "lost");

  return (
    <section>
      <div className="panel-card section-banner">
        <div>
          <span className="eyebrow">MY LOST REPORTS</span>
          <h2>Lost Items</h2>
          <p>
            Track the status of your lost-item reports. Approved matches appear under My Potential
            Matches.
          </p>
        </div>
      </div>

      {myLost.length === 0 ? (
        <div className="empty">
          <FolderSearch size={30} />
          <b>No lost item reports yet</b>
          <span>Use Report Lost Item in the sidebar if you misplaced something on campus.</span>
          <button className="primary" onClick={() => openReportPage("lost")}>
            Report Lost Item
          </button>
        </div>
      ) : (
        <div className="item-grid">
          {myLost.map((item) => (
            <ItemCard
              key={item.id}
              item={item}
              onInvestigate={() => setPage("my-matches")}
            />
          ))}
        </div>
      )}
    </section>
  );
}
