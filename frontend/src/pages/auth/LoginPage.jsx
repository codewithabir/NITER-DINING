import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { UtensilsCrossed, Lock, User, ShieldCheck } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { getHomePathForRole } from "../../utils/constants";

export default function LoginPage() {
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const { login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(identifier, password);
      toast.success(`Welcome back, ${user.full_name || user.username}!`);
      navigate(getHomePathForRole(user.role), { replace: true });
    } catch (err) {
      const msg =
        err.response?.data?.message ||
        err.response?.data?.errors?.non_field_errors?.[0] ||
        "Invalid credentials. Please check your username/email and password.";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-slate-50">
      {/* Left Brand Panel */}
      <div className="lg:w-1/2 bg-brand-900 text-white p-8 lg:p-16 flex flex-col justify-between relative overflow-hidden">
        <div className="relative z-10">
          <div className="inline-flex items-center gap-3">
            <div className="h-11 w-11 rounded-xl bg-white/10 backdrop-blur flex items-center justify-center border border-white/15">
              <UtensilsCrossed className="h-6 w-6 text-amber-400" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">NITER DINING</h1>
              <p className="text-xs text-brand-200">
                National Institute of Textile Engineering and Research
              </p>
            </div>
          </div>

          <div className="mt-14 max-w-md">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-400/15 px-3 py-1 text-xs font-medium text-amber-300 border border-amber-400/20">
              <ShieldCheck className="h-3.5 w-3.5" />
              Smart University Dining &amp; Financial Platform
            </span>
            <h2 className="mt-4 text-3xl lg:text-4xl font-bold tracking-tight leading-tight">
              Transparent Meals, Dynamic QR Verification &amp; Accurate Ledger Billing.
            </h2>
            <p className="mt-4 text-sm lg:text-base text-brand-100/90 leading-relaxed">
              Manage daily Lunch and Dinner requests, view published menus, verify meals
              instantly at the counter, and track every taka of deposits and bazar expenses.
            </p>
          </div>
        </div>

        <div className="relative z-10 mt-12 grid grid-cols-3 gap-4 border-t border-white/10 pt-6 text-xs text-brand-200">
          <div>
            <p className="font-semibold text-white">One-Time QR</p>
            <p className="mt-0.5">SHA-256 verified tokens</p>
          </div>
          <div>
            <p className="font-semibold text-white">Ledger Accurate</p>
            <p className="mt-0.5">Prepaid deposit tracking</p>
          </div>
          <div>
            <p className="font-semibold text-white">Role Secured</p>
            <p className="mt-0.5">Student &amp; Admin portals</p>
          </div>
        </div>
      </div>

      {/* Right Login Form */}
      <div className="flex-1 flex items-center justify-center p-6 lg:p-12">
        <div className="w-full max-w-md">
          <div className="card p-8">
            <h2 className="text-2xl font-bold text-slate-900">Sign in to your account</h2>
            <p className="mt-1.5 text-sm text-slate-500">
              Enter your NITER Student ID / username or email to access your portal.
            </p>

            {error && (
              <div className="mt-5 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-6 space-y-5">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">
                  Username or Email
                </label>
                <div className="relative">
                  <User className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="text"
                    required
                    value={identifier}
                    onChange={(e) => setIdentifier(e.target.value)}
                    placeholder="e.g. admin or student@niter.edu.bd"
                    className="input-field pl-10"
                    autoComplete="username"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">
                  Password
                </label>
                <div className="relative">
                  <Lock className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="input-field pl-10"
                    autoComplete="current-password"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="btn-primary w-full py-2.5"
              >
                {submitting ? "Signing in..." : "Sign In"}
              </button>
            </form>
          </div>

          <p className="mt-6 text-center text-xs text-slate-400">
            NITER DINING &copy; {new Date().getFullYear()} &middot; Role-Based Dining Management
          </p>
        </div>
      </div>
    </div>
  );
}
