import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "../../lib/auth";
import { useToast } from "../../components/Toast";

export default function AdminLogin() {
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
      const user = await login(username, password, { adminOnly: true });
      toast(`Welcome back, ${user.full_name}`, "success");
      navigate("/admin", { replace: true });
    } catch (err) {
      toast(err.response?.data?.detail || "Admin login failed", "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex">
      <div className="hidden lg:flex w-1/2 bg-brand-900 text-white items-center justify-center p-12 relative overflow-hidden">
        <div
          className="absolute inset-0 opacity-20"
          style={{
            backgroundImage:
              "radial-gradient(circle at 20% 20%, #f5b84a 0, transparent 40%), radial-gradient(circle at 80% 70%, #3fa07a 0, transparent 45%)",
          }}
        />
        <div className="relative max-w-md">
          <div className="w-16 h-16 rounded-2xl bg-accent-500 flex items-center justify-center text-brand-900 mb-6">
            <ShieldCheck size={34} />
          </div>
          <h1 className="text-4xl font-display font-extrabold mb-3">NITER DINING</h1>
          <p className="text-brand-100 text-lg">
            Administration &amp; Management Portal. Sign in with your staff credentials to manage students, meals, deposits, and bazar expenses.
          </p>
        </div>
      </div>

      <div className="flex-1 flex items-center justify-center p-6 bg-white">
        <form onSubmit={submit} className="w-full max-w-sm space-y-5">
          <div>
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-brand-700 bg-brand-50 px-2.5 py-1 rounded-full mb-3">
              <ShieldCheck size={14} /> Admin Portal
            </div>
            <h2 className="text-2xl font-display font-bold text-ink-900">Admin Sign in</h2>
            <p className="text-ink-500 text-sm mt-1">Sign in with your administrator or manager credentials</p>
          </div>
          <div>
            <label className="label">Admin Username</label>
            <input
              className="input"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="e.g. superadmin"
              required
              autoFocus
            />
          </div>
          <div>
            <label className="label">Password</label>
            <input
              className="input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>
          <button className="btn-primary w-full" disabled={loading}>
            {loading ? "Signing in…" : "Sign in to Admin"}
          </button>
          <div className="text-xs text-ink-400 text-center space-y-2 pt-2">
            <div>Demo: superadmin / admin12345 · manager / manager12345</div>
            <div>
              Student?{" "}
              <Link to="/login" className="text-brand-700 font-medium hover:underline">
                Go to Student Sign in
              </Link>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
