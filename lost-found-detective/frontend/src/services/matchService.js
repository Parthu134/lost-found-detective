import { apiRequest } from "./api";

export function fetchMatchesForLostItem(lostItemId, token = "") {
  return apiRequest(`/matches/${encodeURIComponent(lostItemId)}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
}

export function fetchInvestigatorMatches(lostItemId, token = "") {
  return apiRequest(`/investigator/matches/${encodeURIComponent(lostItemId)}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
}
