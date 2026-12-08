import { postJson } from "./api";

export function confirmItemRecovery({ foundItemId, lostItemId = null }) {
  return postJson(`/items/${encodeURIComponent(foundItemId)}/recover`, {
    lost_item_id: lostItemId,
  });
}
