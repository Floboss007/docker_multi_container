// Thin fetch wrapper around the FastAPI backend.
// Base URL is relative ("/api") so the same build works behind Nginx in the VM.

const BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (res.status === 204) return null;

  const text = await res.text();
  const body = text ? JSON.parse(text) : null;

  if (!res.ok) {
    const detail = body && body.detail ? body.detail : res.statusText;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return body;
}

export const api = {
  listItems: () => request("/items"),
  getItem: (id) => request(`/items/${id}`),
  createItem: (data) =>
    request("/items", { method: "POST", body: JSON.stringify(data) }),
  updateItem: (id, data) =>
    request(`/items/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deleteItem: (id) => request(`/items/${id}`, { method: "DELETE" }),
};

// Health lives outside the /api prefix, so call it directly.
export async function fetchReady() {
  const res = await fetch("/health/ready");
  if (!res.ok) throw new Error("not ready");
  return res.json();
}
