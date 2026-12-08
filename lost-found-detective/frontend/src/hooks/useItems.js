import { useMemo, useState } from "react";
import { useDetective } from "../context/DetectiveContext";

export function useItems() {
  const { items, loadingItems, loadItems } = useDetective();
  const [searchQuery, setSearchQuery] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");

  const lostItems = useMemo(
    () => items.filter((x) => x.item_type === "lost"),
    [items]
  );
  const foundItems = useMemo(
    () => items.filter((x) => x.item_type === "found"),
    [items]
  );
  const recoveredItems = useMemo(
    () => items.filter((x) => x.status === "recovered"),
    [items]
  );
  const openLostItems = useMemo(
    () => lostItems.filter((x) => x.status !== "recovered"),
    [lostItems]
  );
  const activeFoundItems = useMemo(
    () => foundItems.filter((x) => x.status !== "recovered"),
    [foundItems]
  );

  const filteredItems = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return items.filter((item) => {
      if (typeFilter !== "all" && item.item_type !== typeFilter) return false;
      if (statusFilter !== "all" && item.status !== statusFilter) return false;
      if (!q) return true;
      return (
        (item.title || "").toLowerCase().includes(q) ||
        (item.description || "").toLowerCase().includes(q) ||
        (item.location || "").toLowerCase().includes(q) ||
        (item.category || "").toLowerCase().includes(q)
      );
    });
  }, [items, searchQuery, typeFilter, statusFilter]);

  const potentialAlert = useMemo(() => {
    if (openLostItems.length === 0 || activeFoundItems.length === 0) return null;
    for (const lost of openLostItems) {
      const catMatch = activeFoundItems.find(
        (f) => f.category?.toLowerCase() === lost.category?.toLowerCase()
      );
      if (catMatch) return { lost, found: catMatch };
    }
    return { lost: openLostItems[0], found: activeFoundItems[0] };
  }, [openLostItems, activeFoundItems]);

  return {
    items,
    loadingItems,
    loadItems,
    lostItems,
    foundItems,
    recoveredItems,
    openLostItems,
    activeFoundItems,
    filteredItems,
    potentialAlert,
    searchQuery,
    setSearchQuery,
    typeFilter,
    setTypeFilter,
    statusFilter,
    setStatusFilter,
  };
}
