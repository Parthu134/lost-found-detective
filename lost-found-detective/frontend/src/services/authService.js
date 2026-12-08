import { apiRequest, postJson } from "./api";

export function fetchCurrentUser(token) {
  return apiRequest("/auth/me", {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
}

export function loginAdminAccount({ username, password }) {
  return postJson("/auth/admin/login", { username, password });
}

export function fetchAdminSession(token = "") {
  return apiRequest("/auth/admin/session", {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
}

export function logoutAdminAccount() {
  return postJson("/auth/admin/logout", {});
}

export function updateMyProfile(payload, token) {
  return apiRequest("/auth/me/profile", {
    method: "POST",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
}

export function fetchStudentDashboard(token) {
  return apiRequest("/student/dashboard", {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
}

export function fetchStudentApprovedMatches(token) {
  return apiRequest("/student/matches", {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
}
