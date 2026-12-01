import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth, homeForRole } from "../lib/auth";
import { useToast } from "../components/Toast";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const user = await login(username, password);
      toast(`Welcome back, ${user.full_name}`, "success");
      navigate(homeForRole(user.role), { replace: true });
    } catch (err) {
      toast(err.response?.data?.detail || "Login failed", "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex">
      <div className="hidden lg:flex w-1/2 bg-brand-800 text-white items-center justify-center p-12 relative overflow-hidden">
        <div className="absolute inset-0 opacity-20" style={{ backgroundImage: "radial-gradient(circle at 20% 20%, #f5b84a 0, transparent 40%), radial-gradient(circle at 80% 70%, #3fa07a 0, transparent 45%)" }} />
        <div className="relative max-w-md">
          <div className="w-16 h-16 rounded-2xl bg-accent-500 flex items-center justify-center font-display font-extrabold text-3xl text-brand-900 mb-6">N</div>
          <h1 className="text-4xl font-display font-extrabold mb-3">NITER DINING</h1>
          <p className="text-brand-100 text-lg">Smart university dining & financial management. Track meals, balances, and bazar expenses in one place.</p>
        </div>
      </div>
      <div className="flex-1 flex items-center justify-center p-6">
        <form onSubmit={submit} className="w-full max-w-sm space-y-5">
          <div>
            <h2 className="text-2xl font-display font-bold">Sign in</h2>
            <p className="text-ink-500 text-sm mt-1">Use your NITER credentials</p>
          </div>
          <div>
            <label className="label">Username / Student ID</label>
            <input className="input" value={username} onChange={(e) => setUsername(e.target.value)} required autoFocus />
          </div>
          <div>
            <label className="label">Password</label>
            <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </div>
          <button className="btn-primary w-full" disabled={loading}>{loading ? "Signing in…" : "Sign in"}</button>
          <div className="text-xs text-ink-400 text-center">Demo: superadmin/admin12345 · S2023001/student12345</div>
        </form>
      </div>
    </div>
  );
}
