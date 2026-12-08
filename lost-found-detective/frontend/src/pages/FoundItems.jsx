import { Package } from "lucide-react";
import { ItemCard } from "../components/items/ItemCard";
import { useDetective } from "../context/DetectiveContext";

export function FoundItems() {
  const { myItems, openReportPage } = useDetective();
  const myFound = myItems.filter((x) => x.item_type === "found");

  return (
    <section>
      <div className="panel-card section-banner">
        <div>
          <span className="eyebrow">MY FOUND REPORTS</span>
          <h2>Found Items</h2>
          <p>
            Track the status of items you found on campus. Other students cannot view your private
            details without your consent and investigator approval.
          </p>
        </div>
      </div>

      {myFound.length === 0 ? (
        <div className="empty">
          <Package size={30} />
          <b>No found item reports yet</b>
          <span>Use Report Found Item in the sidebar to log an item you found on campus.</span>
          <button className="primary" onClick={() => openReportPage("found")}>
            Report Found Item
          </button>
        </div>
      ) : (
        <div className="item-grid">
          {myFound.map((item) => (
            <ItemCard key={item.id} item={item} />
          ))}
        </div>
      )}
    </section>
  );
}
