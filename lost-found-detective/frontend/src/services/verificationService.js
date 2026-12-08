import { postJson } from "./api";
import { apiRequest } from "./api";

export function verifyOwnershipClaim({ lostItemId, foundItemId, answer }, token = "") {
  if (token) {
    return apiRequest("/verify", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        lost_item_id: lostItemId,
        found_item_id: foundItemId,
        answer: answer.trim(),
      }),
    });
  }
  return postJson("/verify", {
    lost_item_id: lostItemId,
    found_item_id: foundItemId,
    answer: answer.trim(),
  });
}
