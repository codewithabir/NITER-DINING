import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { GoogleLogin } from "@react-oauth/google";
import { UtensilsCrossed, Lock, User, ShieldCheck, UserPlus, LogIn } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { authApi } from "../../api/authApi";
import { getHomePathForRole } from "../../utils/constants";
import { extractApiError } from "../../utils/formatters";

const HAS_GOOGLE_CLIENT_ID = Boolean(import.meta.env.VITE_GOOGLE_CLIENT_ID);

export default function LoginPage() {
  const [mode, setMode] = useState("signin"); // "signin" | "signup"
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  // Google onboarding state for brand-new students
  const [onboarding, setOnboarding] = useState(null); // { credential, email, full_name }
  const [batches, setBatches] = useState([]);
  const [studentId, setStudentId] = useState("");
  const [batchId, setBatchId] = useState("");
  const [roomNumber, setRoomNumber] = useState("");
  const [phone, setPhone] = useState("");

  const { login, loginWithTokens } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  useEffect(() => {
    if (onboarding && batches.length === 0) {
      authApi.getPublicBatches().then((list) => {
        setBatches(list);
        if (list.length) setBatchId(String(list[0].id));
      });
    }
  }, [onboarding, batches.length]);

  const handleSignIn = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(identifier, password);
      toast.success(`Welcome back, ${user.full_name || user.username}!`);
      navigate(getHomePathForRole(user.role), { replace: true });
    } catch (err) {
      setError(
        extractApiError(
          err,
          "Invalid credentials. Please check your username/email and password."
        )
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleGoogleSuccess = async (credentialResponse) => {
    setError("");
    const credential = credentialResponse?.credential;
    if (!credential) {
      setError("Google sign-in did not return a credential.");
      return;
    }
    setSubmitting(true);
    try {
      const data = await authApi.googleAuth(credential);
      if (data.needs_onboarding) {
        setOnboarding({
          credential,
          email: data.email,
          full_name: data.full_name,
        });
        toast.info("Google account verified! Complete your NITER Student ID & Batch.");
      } else {
        const user = loginWithTokens(data);
        toast.success(`Welcome, ${user.full_name || user.username}!`);
        navigate(getHomePathForRole(user.role), { replace: true });
      }
    } catch (err) {
      setError(extractApiError(err, "Google authentication failed."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleCompleteSignup = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const data = await authApi.googleCompleteSignup({
        credential: onboarding.credential,
        student_id: studentId,
        batch: Number(batchId),
        room_number: roomNumber,
        phone,
        full_name: onboarding.full_name,
      });
      const user = loginWithTokens(data);
      toast.success(`Account created! Welcome to NITER DINING, ${user.full_name}!`);
      navigate(getHomePathForRole(user.role), { replace: true });
    } catch (err) {
      setError(extractApiError(err, "Could not complete registration."));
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

      {/* Right Auth Panel */}
      <div className="flex-1 flex items-center justify-center p-6 lg:p-12">
        <div className="w-full max-w-md">
          <div className="card p-8">
            {/* Two-Option Mode Switcher: Sign In vs Sign Up */}
            {!onboarding && (
              <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-100 mb-6">
                <button
                  type="button"
                  onClick={() => {
                    setMode("signin");
                    setError("");
                  }}
                  className={`flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-semibold transition ${
                    mode === "signin"
                      ? "bg-white text-brand-900 shadow-sm"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  <LogIn className="h-4 w-4" />
                  Sign In
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMode("signup");
                    setError("");
                  }}
                  className={`flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-semibold transition ${
                    mode === "signup"
                      ? "bg-white text-brand-900 shadow-sm"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  <UserPlus className="h-4 w-4" />
                  Sign Up
                </button>
              </div>
            )}

            {error && (
              <div className="mb-5 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
                {error}
              </div>
            )}

            {onboarding ? (
              /* Step 2 of Google Sign Up: Student ID & Batch */
              <form onSubmit={handleCompleteSignup} className="space-y-4">
                <div>
                  <h2 className="text-xl font-bold text-slate-900">
                    Complete Student Profile
                  </h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Verified Google account: <strong>{onboarding.email}</strong>
                  </p>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    NITER Student ID *
                  </label>
                  <input
                    required
                    value={studentId}
                    onChange={(e) => setStudentId(e.target.value)}
                    placeholder="e.g. NITER-23-045"
                    className="input-field"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Academic Batch *
                  </label>
                  <select
                    required
                    value={batchId}
                    onChange={(e) => setBatchId(e.target.value)}
                    className="input-field"
                  >
                    {batches.map((b) => (
                      <option key={b.id} value={b.id}>
                        {b.name} ({b.code})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Room Number
                    </label>
                    <input
                      value={roomNumber}
                      onChange={(e) => setRoomNumber(e.target.value)}
                      placeholder="e.g. 304"
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Phone
                    </label>
                    <input
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      placeholder="01XXXXXXXXX"
                      className="input-field"
                    />
                  </div>
                </div>

                <div className="flex gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setOnboarding(null)}
                    className="btn-secondary flex-1"
                  >
                    Back
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="btn-primary flex-1"
                  >
                    {submitting ? "Creating..." : "Create Account"}
                  </button>
                </div>
              </form>
            ) : mode === "signin" ? (
              /* Existing Account: Sign In */
              <div>
                <h2 className="text-2xl font-bold text-slate-900">
                  Sign in to your account
                </h2>
                <p className="mt-1.5 text-sm text-slate-500">
                  Enter your NITER Student ID / username or email.
                </p>

                <form onSubmit={handleSignIn} className="mt-6 space-y-4">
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
                        placeholder="e.g. admin or NITER-22-001"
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

                {HAS_GOOGLE_CLIENT_ID && (
                  <div className="mt-5 pt-5 border-t border-slate-200 flex flex-col items-center gap-3">
                    <span className="text-xs text-slate-400">or sign in with Google</span>
                    <GoogleLogin
                      onSuccess={handleGoogleSuccess}
                      onError={() => setError("Google sign-in was cancelled or failed.")}
                      text="signin_with"
                      shape="rectangular"
                      width="320"
                    />
                  </div>
                )}
              </div>
            ) : (
              /* New Account: Sign Up with Google */
              <div className="space-y-5">
                <div>
                  <h2 className="text-2xl font-bold text-slate-900">
                    Create a Student Account
                  </h2>
                  <p className="mt-1.5 text-sm text-slate-500">
                    Sign up quickly using your Google account, then enter your NITER Student
                    ID and Batch.
                  </p>
                </div>

                {HAS_GOOGLE_CLIENT_ID ? (
                  <div className="py-4 flex flex-col items-center gap-3 rounded-xl border border-slate-200 bg-slate-50/60 p-6">
                    <GoogleLogin
                      onSuccess={handleGoogleSuccess}
                      onError={() => setError("Google sign-up was cancelled or failed.")}
                      text="signup_with"
                      shape="rectangular"
                      size="large"
                      width="300"
                    />
                    <p className="text-xs text-slate-500 text-center">
                      Your Google email is verified automatically.
                    </p>
                  </div>
                ) : (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 space-y-1.5">
                    <p className="font-semibold">Google Client ID not configured yet</p>
                    <p>
                      Add <code className="font-mono">VITE_GOOGLE_CLIENT_ID</code> in{" "}
                      <code className="font-mono">frontend/.env</code> (and{" "}
                      <code className="font-mono">GOOGLE_CLIENT_ID</code> in{" "}
                      <code className="font-mono">backend/.env</code>) to enable the{" "}
                      <strong>Sign up with Google</strong> button.
                    </p>
                  </div>
                )}
              </div>
            )}
          </div>

          <p className="mt-6 text-center text-xs text-slate-400">
            NITER DINING &copy; {new Date().getFullYear()} &middot; Role-Based Dining Management
          </p>
        </div>
      </div>
    </div>
  );
}
