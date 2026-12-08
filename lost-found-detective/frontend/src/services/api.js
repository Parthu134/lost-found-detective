import { API_BASE_URL } from "../config/env";

const DEFAULT_TIMEOUT_MS = 15000;

export async function apiRequest(path, options = {}) {
  const { timeoutMs = DEFAULT_TIMEOUT_MS, ...fetchOptions } = options;
  const controller = new AbortController();
  const timerId = setTimeout(() => controller.abort(), timeoutMs);

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      credentials: "include",
      ...fetchOptions,
      signal: controller.signal,
    });
  } catch (err) {
    if (err.name === "AbortError") {
      const timeoutErr = new Error(
        `Request timed out after ${Math.round(timeoutMs / 1000)}s. Check that the backend server is running at ${API_BASE_URL}.`
      );
      timeoutErr.code = "TIMEOUT";
      throw timeoutErr;
    }
    const netErr = new Error(
      `Cannot reach backend server at ${API_BASE_URL}. Please ensure FastAPI is running.`
    );
    netErr.code = "NETWORK";
    throw netErr;
  } finally {
    clearTimeout(timerId);
  }

  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const payload = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    const detail =
      typeof payload === "object" && payload !== null
        ? payload.detail || payload.message
        : payload;
    const error = new Error(detail || `Request failed (${response.status})`);
    error.status = response.status;
    throw error;
  }
  return payload;
}

export function postJson(path, body, options = {}) {
  return apiRequest(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    body: JSON.stringify(body),
    ...options,
  });
}

export function postFormData(path, formData, options = {}) {
  return apiRequest(path, {
    method: "POST",
    body: formData,
    ...options,
  });
}
