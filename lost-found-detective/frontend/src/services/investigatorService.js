import { apiRequest } from "./api";

function authHeaders(token) {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export function fetchInvestigatorOverview(token = "") {
  return apiRequest("/investigator/overview", { headers: authHeaders(token) });
}

export function fetchInvestigatorItems(filters = {}, token = "") {
  const params = new URLSearchParams();
  if (filters.item_type) params.set("item_type", filters.item_type);
  if (filters.category && filters.category !== "all") params.set("category", filters.category);
  if (filters.workflow_status && filters.workflow_status !== "all") {
    params.set("workflow_status", filters.workflow_status);
  }
  if (filters.location) params.set("location", filters.location);
  if (filters.q) params.set("q", filters.q);
  const query = params.toString();
  return apiRequest(
    query ? `/investigator/items?${query}` : "/investigator/items",
    { headers: authHeaders(token) }
  );
}

export function updateInvestigatorItemStatus(itemId, workflowStatus, token = "") {
  return apiRequest(`/investigator/items/${encodeURIComponent(itemId)}/status`, {
    method: "PATCH",
    headers: { ...authHeaders(token), "Content-Type": "application/json" },
    body: JSON.stringify({ workflow_status: workflowStatus }),
  });
}

export function fetchInvestigatorReviews(token = "") {
  return apiRequest("/investigator/reviews", { headers: authHeaders(token) });
}

export function submitMatchReviewDecision(payload, token = "") {
  return apiRequest("/investigator/reviews", {
    method: "POST",
    headers: { ...authHeaders(token), "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function previewMatchNotifications(payload, token = "") {
  return apiRequest("/investigator/notifications/preview", {
    method: "POST",
    headers: { ...authHeaders(token), "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function sendMatchNotifications(payload, token = "") {
  return apiRequest("/investigator/notifications/send", {
    method: "POST",
    headers: { ...authHeaders(token), "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function fetchNotificationHistory(token = "", matchId = "") {
  const query = matchId ? `?match_id=${encodeURIComponent(matchId)}` : "";
  return apiRequest(`/investigator/notifications${query}`, {
    headers: authHeaders(token),
  });
}

export function confirmInvestigatorHandover(foundItemId, payload, token = "") {
  return apiRequest(`/investigator/handover/${encodeURIComponent(foundItemId)}`, {
    method: "POST",
    headers: { ...authHeaders(token), "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function fetchRecoveryAndAudit(token = "") {
  return apiRequest("/investigator/recovery", { headers: authHeaders(token) });
}

export function fetchAdminUsers(token = "") {
  return apiRequest("/admin/users", { headers: authHeaders(token) });
}

export function assignAdminUserRole(userId, role, token = "") {
  return apiRequest(`/admin/users/${encodeURIComponent(userId)}/role`, {
    method: "PATCH",
    headers: { ...authHeaders(token), "Content-Type": "application/json" },
    body: JSON.stringify({ role }),
  });
}

export function fetchAdminSettings(token = "") {
  return apiRequest("/admin/settings", { headers: authHeaders(token) });
}

export function fetchInvestigatorInvestigations(lostItemId = "", token = "") {
  const query = lostItemId ? `?lost_item_id=${encodeURIComponent(lostItemId)}` : "";
  return apiRequest(`/investigator/investigations${query}`, { headers: authHeaders(token) });
}

export function runAutomatedInvestigation(itemId, token = "") {
  return apiRequest(`/investigator/investigations/${encodeURIComponent(itemId)}/run`, {
    method: "POST",
    headers: authHeaders(token),
  });
}

export function submitVerificationDecision(payload, token = "") {
  return apiRequest("/investigator/verification/decision", {
    method: "POST",
    headers: { ...authHeaders(token), "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}
