const BASE = import.meta.env.VITE_API_URL || "/api";
const TOKEN_KEY = "ht_token";
export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY));

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; }
}

async function request(path, { method = "GET", body, raw = false } = {}) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  let res;
  try {
    res = await fetch(`${BASE}${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined });
  } catch {
    throw new ApiError("Cannot reach the server. Check that the backend is running and try again.", 0);
  }
  if (raw && res.ok) return res.blob();
  let data = {};
  try { data = await res.json(); } catch { /* non-JSON body */ }
  if (!res.ok) throw new ApiError(data.error || "Something went wrong. Please try again.", res.status);
  return data;
}

export const api = {
  register: (b) => request("/auth/register", { method: "POST", body: b }),
  login: (b) => request("/auth/login", { method: "POST", body: b }),
  symptoms: () => request("/symptoms"),
  predict: (symptoms) => request("/predict", { method: "POST", body: { symptoms } }),
  analyze: (b) => request("/analyze", { method: "POST", body: b }),
  save: (symptoms) => request("/predictions/save", { method: "POST", body: { symptoms } }),
  history: () => request("/predictions/history"),
  remove: (id) => request(`/predictions/${id}`, { method: "DELETE" }),
  report: (id) => request(`/predictions/${id}/report`, { raw: true }),
  profile: () => request("/profile"),
  updateProfile: (b) => request("/profile", { method: "PUT", body: b }),
};
