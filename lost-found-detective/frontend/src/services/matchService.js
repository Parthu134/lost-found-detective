import { apiRequest } from "./api";

export function fetchMatchesForLostItem(lostItemId) {
  return apiRequest(`/matches/${encodeURIComponent(lostItemId)}`);
}

export function fetchInvestigatorMatches(lostItemId, token) {
  return apiRequest(`/investigator/matches/${encodeURIComponent(lostItemId)}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
}
