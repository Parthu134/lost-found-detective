import { apiRequest, postFormData } from "./api";

export function fetchItems(filters = {}, token = "") {
  const params = new URLSearchParams();
  if (filters.item_type && filters.item_type !== "all") params.set("item_type", filters.item_type);
  if (filters.status && filters.status !== "all") params.set("status", filters.status);
  if (filters.category && filters.category !== "all") params.set("category", filters.category);
  if (filters.q) params.set("q", filters.q);
  if (filters.scope) params.set("scope", filters.scope);
  const query = params.toString();
  const headers = token ? { Authorization: `Bearer ${token}` } : undefined;
  return apiRequest(query ? `/items?${query}` : "/items", headers ? { headers } : {});
}

export function fetchMyItems(filters = {}, token = "") {
  const params = new URLSearchParams();
  if (filters.item_type && filters.item_type !== "all") params.set("item_type", filters.item_type);
  if (filters.status && filters.status !== "all") params.set("status", filters.status);
  if (filters.category && filters.category !== "all") params.set("category", filters.category);
  if (filters.q) params.set("q", filters.q);
  const query = params.toString();
  const headers = token ? { Authorization: `Bearer ${token}` } : undefined;
  return apiRequest(query ? `/items/my?${query}` : "/items/my", headers ? { headers } : {});
}

export function fetchHealth() {
  return apiRequest("/health");
}

export function createItemReport(type, formState, token = "", studentProfile = null) {
  const fd = new FormData();
  fd.append("item_type", type);
  fd.append("title", formState.title.trim());
  fd.append("category", formState.category);
  fd.append("description", formState.description.trim());
  fd.append("location", formState.location.trim());
  fd.append("reported_at", new Date(formState.reported_at).toISOString());
  if (type === "found") {
    fd.append("private_clue", formState.private_clue.trim());
  }
  const name = formState.reporter_name?.trim() || studentProfile?.full_name || "";
  const email = formState.reporter_email?.trim() || studentProfile?.email || "";
  const phone = formState.reporter_phone?.trim() || studentProfile?.phone_whatsapp || "";
  const pref = formState.preferred_channel || studentProfile?.preferred_channel || "email";
  const consent =
    formState.contact_consent !== undefined
      ? formState.contact_consent
      : studentProfile?.contact_consent ?? true;

  if (name) fd.append("reporter_name", name);
  if (email) fd.append("reporter_email", email);
  if (phone) fd.append("reporter_phone", phone);
  fd.append("preferred_channel", pref);
  fd.append("contact_consent", String(Boolean(consent)));
  fd.append("image", formState.image);

  if (token) {
    return apiRequest("/items", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: fd,
    });
  }
  return postFormData("/items", fd);
}
