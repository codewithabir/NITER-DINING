import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";

export const api = axios.create({ baseURL: API_BASE });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

let refreshing = null;
api.interceptors.response.use(
  (r) => r,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry && localStorage.getItem("refresh")) {
      original._retry = true;
      try {
        if (!refreshing) {
          refreshing = axios.post("/api/v1/auth/refresh/", { refresh: localStorage.getItem("refresh") }).then((r) => {
            localStorage.setItem("access", r.data.access);
            if (r.data.refresh) localStorage.setItem("refresh", r.data.refresh);
            refreshing = null;
            return r.data.access;
          }).catch((e) => { refreshing = null; throw e; });
        }
        const access = await refreshing;
        original.headers.Authorization = `Bearer ${access}`;
        return api(original);
      } catch {
        localStorage.removeItem("access");
        localStorage.removeItem("refresh");
        window.location.href = window.location.pathname.startsWith("/admin") ? "/admin" : "/login";
      }
    }
    return Promise.reject(error);
  }
);

export const money = (v) => (v == null ? "—" : `৳${Number(v).toLocaleString("en-BD", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`);
export const fmtDate = (v) => (v ? new Date(v).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }) : "—");
