import React, { createContext, useContext, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { api } from "./api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadProfile = async () => {
    const { data } = await api.get("/auth/profile/");
    setUser(data);
    return data;
  };

  useEffect(() => {
    const access = localStorage.getItem("access");
    if (access) {
      loadProfile().catch(() => { localStorage.removeItem("access"); localStorage.removeItem("refresh"); }).finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (username, password) => {
    const { data } = await api.post("/auth/login/", { username, password });
    localStorage.setItem("access", data.access);
    localStorage.setItem("refresh", data.refresh);
    setUser(data.user);
    try { await loadProfile(); } catch {}
    return data.user;
  };

  const logout = async () => {
    const refresh = localStorage.getItem("refresh");
    try { await api.post("/auth/logout/", { refresh }); } catch {}
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, loadProfile }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);

export function ProtectedRoute({ children, roles }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-center">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />;
  return children;
}

export function homeForRole(role) {
  if (role === "student") return "/student";
  return "/admin";
}
