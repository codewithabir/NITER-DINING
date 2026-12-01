import React, { useEffect, useRef, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { UserPlus, X } from "lucide-react";
import { useAuth, homeForRole } from "../lib/auth";
import { useToast } from "../components/Toast";

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || "";

function GoogleIcon() {
  return (
    <svg className="w-5 h-5 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fill="#4285F4"
        d="M23.49 12.27c0-.79-.07-1.54-.2-2.27H12v4.51h6.47c-.29 1.48-1.14 2.73-2.4 3.58v3h3.86c2.26-2.09 3.56-5.17 3.56-8.82z"
      />
      <path
        fill="#34A853"
        d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.86-3c-1.08.72-2.45 1.16-4.07 1.16-3.13 0-5.78-2.11-6.73-4.96H1.29v3.09C3.26 21.3 7.31 24 12 24z"
      />
      <path
        fill="#FBBC05"
        d="M5.27 14.29c-.25-.72-.38-1.49-.38-2.29s.14-1.57.38-2.29V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.98-3.09z"
      />
      <path
        fill="#EA4335"
        d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.98 3.09c.95-2.85 3.6-4.96 6.73-4.96z"
      />
    </svg>
  );
}

export default function Login() {
  const { user, loading: authLoading, googleLogin } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();

  const [mode, setMode] = useState("signin"); // "signin" | "signup"
  const [busy, setBusy] = useState(false);
  const [devModalOpen, setDevModalOpen] = useState(false);
  const [devEmail, setDevEmail] = useState("");
  const [devName, setDevName] = useState("");
  const googleBtnRef = useRef(null);

  const handleGoogleCredential = async (response) => {
    if (!response?.credential) return;
    setBusy(true);
    try {
      const loggedInUser = await googleLogin({ credential: response.credential });
      toast(
        loggedInUser.needs_onboarding
          ? "Google account connected! Please complete your student profile."
          : `Welcome back, ${loggedInUser.full_name}`,
        "success"
      );
      navigate(homeForRole(loggedInUser), { replace: true });
    } catch (err) {
      const msg =
        err.response?.data?.detail ||
        (err.response ? `Google sign-in failed (HTTP ${err.response.status})` : "Cannot reach backend server. Make sure the Django server is running.");
      toast(msg, "error");
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return;
    let cancelled = false;

    const initGsi = () => {
      if (cancelled || !window.google?.accounts?.id || !googleBtnRef.current) return;
      window.google.accounts.id.initialize({
        client_id: GOOGLE_CLIENT_ID,
        callback: handleGoogleCredential,
      });
      googleBtnRef.current.innerHTML = "";
      window.google.accounts.id.renderButton(googleBtnRef.current, {
        theme: "outline",
        size: "large",
        width: 340,
        text: mode === "signup" ? "signup_with" : "continue_with",
        shape: "rectangular",
      });
    };

    if (window.google?.accounts?.id) {
      initGsi();
    } else {
      const existing = document.getElementById("google-gsi-script");
      if (existing) {
        existing.addEventListener("load", initGsi);
      } else {
        const script = document.createElement("script");
        script.id = "google-gsi-script";
        script.src = "https://accounts.google.com/gsi/client";
        script.async = true;
        script.defer = true;
        script.onload = initGsi;
        document.head.appendChild(script);
      }
    }

    return () => {
      cancelled = true;
    };
  }, [mode]);

  if (!authLoading && user) {
    return <Navigate to={homeForRole(user)} replace />;
  }

  const handleDevGoogleSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const loggedInUser = await googleLogin({
        email: devEmail.trim(),
        full_name: devName.trim(),
        dev_mode: true,
      });
      setDevModalOpen(false);
      toast(
        loggedInUser.needs_onboarding
          ? "Gmail connected! Enter your Student ID & Batch to finish setup."
          : `Welcome back, ${loggedInUser.full_name}`,
        "success"
      );
      navigate(homeForRole(loggedInUser), { replace: true });
    } catch (err) {
      const msg =
        err.response?.data?.detail ||
        (err.response ? `Google sign-in failed (HTTP ${err.response.status})` : "Cannot reach backend server. Make sure the Django server is running.");
      toast(msg, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex">
      <div className="hidden lg:flex w-1/2 bg-brand-800 text-white items-center justify-center p-12 relative overflow-hidden">
        <div
          className="absolute inset-0 opacity-20"
          style={{
            backgroundImage:
              "radial-gradient(circle at 20% 20%, #f5b84a 0, transparent 40%), radial-gradient(circle at 80% 70%, #3fa07a 0, transparent 45%)",
          }}
        />
        <div className="relative max-w-md">
          <div className="w-16 h-16 rounded-2xl bg-accent-500 flex items-center justify-center font-display font-extrabold text-3xl text-brand-900 mb-6">
            N
          </div>
          <h1 className="text-4xl font-display font-extrabold mb-3">NITER DINING</h1>
          <p className="text-brand-100 text-lg">
            Smart university dining &amp; financial management. Sign in with your Google account to manage meals, QR passes, and wallet balance.
          </p>
        </div>
      </div>

      <div className="flex-1 flex items-center justify-center p-6 bg-white">
        <div className="w-full max-w-sm space-y-6">
          <div>
            <h2 className="text-2xl font-display font-bold text-ink-900">
              {mode === "signup" ? "Create Student Account" : "Student Sign in"}
            </h2>
            <p className="text-ink-500 text-sm mt-1">
              {mode === "signup"
                ? "Sign up with your Gmail account, then enter your Student ID and Batch."
                : "Sign in with your Google account to access NITER Dining."}
            </p>
          </div>

          {GOOGLE_CLIENT_ID ? (
            <div className="space-y-3">
              <div ref={googleBtnRef} className="flex justify-center" />
            </div>
          ) : (
            <div className="space-y-3">
              <button
                type="button"
                disabled={busy}
                onClick={() => setDevModalOpen(true)}
                className="w-full flex items-center justify-center gap-3 px-4 py-3 rounded-xl border border-ink-200 bg-white hover:bg-ink-50 text-ink-800 font-medium shadow-sm transition"
              >
                <GoogleIcon />
                <span>{mode === "signup" ? "Sign up with Google" : "Continue with Google"}</span>
              </button>
            </div>
          )}

          <div className="relative">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-ink-200" />
            </div>
            <div className="relative flex justify-center text-xs uppercase">
              <span className="bg-white px-2 text-ink-400">
                {mode === "signup" ? "Already registered?" : "New to NITER Dining?"}
              </span>
            </div>
          </div>

          {mode === "signin" ? (
            <button
              type="button"
              onClick={() => {
                setMode("signup");
                if (!GOOGLE_CLIENT_ID) setDevModalOpen(true);
              }}
              className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-brand-50 hover:bg-brand-100 text-brand-800 font-semibold text-sm transition"
            >
              <UserPlus size={17} />
              Sign Up with Google
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setMode("signin")}
              className="w-full px-4 py-2.5 rounded-xl border border-ink-200 hover:bg-ink-50 text-ink-700 font-medium text-sm transition"
            >
              Back to Sign in
            </button>
          )}

          <div className="text-xs text-ink-400 text-center pt-2">
            Administrator or Staff?{" "}
            <Link to="/admin" className="text-brand-700 font-medium hover:underline">
              Admin Login
            </Link>
          </div>
        </div>
      </div>

      {devModalOpen && !GOOGLE_CLIENT_ID && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md p-6 space-y-5 relative">
            <button
              type="button"
              onClick={() => setDevModalOpen(false)}
              className="absolute right-4 top-4 p-1.5 rounded-lg text-ink-400 hover:bg-ink-100 hover:text-ink-700"
              aria-label="Close"
            >
              <X size={18} />
            </button>

            <div className="flex items-center gap-3">
              <GoogleIcon />
              <div>
                <h3 className="font-display font-bold text-lg text-ink-900">
                  {mode === "signup" ? "Sign up with Google" : "Sign in with Google"}
                </h3>
                <p className="text-xs text-ink-500">
                  Local dev mode — set <code className="bg-ink-100 px-1 rounded">VITE_GOOGLE_CLIENT_ID</code> for live Google OAuth
                </p>
              </div>
            </div>

            <form onSubmit={handleDevGoogleSubmit} className="space-y-4">
              <div>
                <label className="label">Gmail Address</label>
                <input
                  className="input"
                  type="email"
                  placeholder="yourname@gmail.com"
                  value={devEmail}
                  onChange={(e) => setDevEmail(e.target.value)}
                  required
                  autoFocus
                />
              </div>
              <div>
                <label className="label">Full Name (optional for returning users)</label>
                <input
                  className="input"
                  type="text"
                  placeholder="e.g. Arif Rahman"
                  value={devName}
                  onChange={(e) => setDevName(e.target.value)}
                />
              </div>
              <button className="btn-primary w-full" disabled={busy}>
                {busy ? "Continuing…" : "Continue with Google"}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
