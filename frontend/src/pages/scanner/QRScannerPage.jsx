import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Html5Qrcode } from "html5-qrcode";
import {
  Camera,
  CameraOff,
  RefreshCw,
  CheckCircle2,
  XCircle,
  ArrowLeft,
  UserCheck,
} from "lucide-react";
import { managerApi } from "../../api/managerApi";
import { adminApi } from "../../api/adminApi";
import { StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError, formatDateTime, getTodayISO } from "../../utils/formatters";

export default function QRScannerPage() {
  const scannerRef = useRef(null);
  const lastScannedRef = useRef({ token: "", ts: 0 });

  const [scanning, setScanning] = useState(false);
  const [facingMode, setFacingMode] = useState("environment");
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [cameraError, setCameraError] = useState("");

  // Quick manual verification fallback by Student ID
  const [mealTypes, setMealTypes] = useState([]);
  const [manualId, setManualId] = useState("");
  const [manualMealType, setManualMealType] = useState("");
  const [manualReason, setManualReason] = useState("Counter manual verification");

  const loadHistory = async () => {
    try {
      const res = await managerApi.getVerificationHistory();
      setHistory((res.results || res).slice(0, 15));
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadHistory();
    adminApi.getMealTypes().then((types) => {
      setMealTypes(types);
      if (types.length) setManualMealType(String(types[0].id));
    });
    return () => {
      stopScanner();
    };
  }, []);

  const handleDecodedToken = async (decodedText) => {
    const now = Date.now();
    // Debounce repeated frames of the exact same QR within 3 seconds
    if (
      lastScannedRef.current.token === decodedText &&
      now - lastScannedRef.current.ts < 3000
    ) {
      return;
    }
    lastScannedRef.current = { token: decodedText, ts: now };

    try {
      const data = await managerApi.verifyQR(decodedText);
      setResult({ ok: true, ...data });
    } catch (err) {
      const data = err.response?.data || {};
      setResult({
        ok: false,
        code: data.code || "ERROR",
        message: data.message || extractApiError(err, "QR Verification failed."),
        student_name: data.student_name,
        student_id: data.student_id,
      });
    } finally {
      loadHistory();
    }
  };

  const startScanner = async (mode = facingMode) => {
    setCameraError("");
    try {
      if (!scannerRef.current) {
        scannerRef.current = new Html5Qrcode("niter-qr-reader");
      }
      await scannerRef.current.start(
        { facingMode: mode },
        { fps: 10, qrbox: { width: 240, height: 240 } },
        (decodedText) => handleDecodedToken(decodedText),
        () => {}
      );
      setScanning(true);
    } catch (err) {
      setCameraError(
        "Unable to access camera. Ensure HTTPS is enabled and camera permissions are granted."
      );
      setScanning(false);
    }
  };

  const stopScanner = async () => {
    try {
      if (scannerRef.current && scannerRef.current.isScanning) {
        await scannerRef.current.stop();
      }
    } catch {
      // ignore stop errors
    } finally {
      setScanning(false);
    }
  };

  const switchCamera = async () => {
    const next = facingMode === "environment" ? "user" : "environment";
    setFacingMode(next);
    if (scanning) {
      await stopScanner();
      await startScanner(next);
    }
  };

  const handleManualVerify = async (e) => {
    e.preventDefault();
    try {
      const rec = await managerApi.manualMealEntry({
        student_id: manualId,
        meal_date: getTodayISO(),
        meal_type: Number(manualMealType),
        reason: manualReason,
      });
      setResult({
        ok: true,
        message: "Manual meal confirmed successfully!",
        student_name: rec.student_name,
        student_id: rec.student_code,
        batch: rec.batch_name,
        meal_type: rec.meal_type_name,
      });
      setManualId("");
    } catch (err) {
      setResult({
        ok: false,
        message: extractApiError(err, "Manual verification failed."),
      });
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-white flex flex-col">
      {/* Mobile-First Top Bar */}
      <header className="px-4 py-3 bg-brand-950 border-b border-white/10 flex items-center justify-between">
        <Link
          to="/admin"
          className="inline-flex items-center gap-2 text-sm font-medium text-brand-200 hover:text-white"
        >
          <ArrowLeft className="h-4 w-4" />
          Portal
        </Link>
        <span className="font-bold tracking-tight text-sm">
          NITER DINING &middot; QR Scanner
        </span>
        <span className="text-xs px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-semibold">
          PWA Ready
        </span>
      </header>

      <main className="flex-1 max-w-xl w-full mx-auto p-4 space-y-5">
        {/* Instant Verification Banner */}
        {result && (
          <div
            className={`rounded-2xl p-5 border-2 ${
              result.ok
                ? "bg-emerald-950/80 border-emerald-400 text-emerald-50"
                : "bg-rose-950/80 border-rose-400 text-rose-50"
            }`}
          >
            <div className="flex items-start gap-3">
              {result.ok ? (
                <CheckCircle2 className="h-8 w-8 text-emerald-400 shrink-0" />
              ) : (
                <XCircle className="h-8 w-8 text-rose-400 shrink-0" />
              )}
              <div className="flex-1">
                <p className="text-lg font-bold">
                  {result.ok ? "MEAL CONFIRMED" : "VERIFICATION REJECTED"}
                </p>
                <p className="text-sm opacity-90">{result.message}</p>
                {result.student_name && (
                  <div className="mt-3 rounded-xl bg-black/25 p-3 text-sm space-y-0.5">
                    <p className="font-bold text-base">{result.student_name}</p>
                    <p className="text-xs opacity-85">
                      ID: {result.student_id}
                      {result.batch ? ` · ${result.batch}` : ""}
                      {result.meal_type ? ` · ${result.meal_type}` : ""}
                    </p>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Camera Viewport */}
        <div className="rounded-2xl bg-slate-900 border border-slate-800 p-4 space-y-4">
          <div
            id="niter-qr-reader"
            className="w-full min-h-[260px] rounded-xl overflow-hidden bg-black flex items-center justify-center"
          />
          {cameraError && (
            <p className="text-xs text-rose-400 text-center">{cameraError}</p>
          )}
          <div className="grid grid-cols-2 gap-3">
            {!scanning ? (
              <button
                onClick={() => startScanner()}
                className="col-span-2 flex items-center justify-center gap-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 py-3.5 font-bold text-white"
              >
                <Camera className="h-5 w-5" />
                Start Camera Scanner
              </button>
            ) : (
              <>
                <button
                  onClick={stopScanner}
                  className="flex items-center justify-center gap-2 rounded-xl bg-rose-600 hover:bg-rose-500 py-3 font-semibold text-white"
                >
                  <CameraOff className="h-4 w-4" />
                  Stop
                </button>
                <button
                  onClick={switchCamera}
                  className="flex items-center justify-center gap-2 rounded-xl bg-slate-800 hover:bg-slate-700 py-3 font-semibold text-white"
                >
                  <RefreshCw className="h-4 w-4" />
                  Switch Cam
                </button>
              </>
            )}
          </div>
        </div>

        {/* Fallback Manual Verification by Student ID */}
        <form
          onSubmit={handleManualVerify}
          className="rounded-2xl bg-slate-900 border border-slate-800 p-4 space-y-3"
        >
          <div className="flex items-center gap-2 text-sm font-bold text-slate-200">
            <UserCheck className="h-4 w-4 text-amber-400" />
            <span>Authorized Manual Verification (Fallback)</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <input
              required
              value={manualId}
              onChange={(e) => setManualId(e.target.value)}
              placeholder="Student ID (e.g. NITER-21-001)"
              className="rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white placeholder-slate-400"
            />
            <select
              value={manualMealType}
              onChange={(e) => setManualMealType(e.target.value)}
              className="rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
            >
              {mealTypes.map((mt) => (
                <option key={mt.id} value={mt.id}>
                  {mt.name} (Today)
                </option>
              ))}
            </select>
          </div>
          <input
            required
            value={manualReason}
            onChange={(e) => setManualReason(e.target.value)}
            placeholder="Reason for manual entry"
            className="w-full rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm text-white"
          />
          <button
            type="submit"
            className="w-full rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold py-2.5 text-sm"
          >
            Confirm Manual Meal Entry
          </button>
        </form>

        {/* Recent Scan History */}
        <div className="rounded-2xl bg-slate-900 border border-slate-800 p-4 space-y-3">
          <h2 className="text-sm font-bold text-slate-200">Recent Scan History</h2>
          {history.length === 0 ? (
            <p className="text-xs text-slate-400">No scans recorded yet.</p>
          ) : (
            <div className="divide-y divide-slate-800">
              {history.map((h) => (
                <div
                  key={h.id}
                  className="py-2.5 flex items-center justify-between gap-2 text-xs"
                >
                  <div>
                    <p className="font-semibold text-white">
                      {h.student_name || "Unknown Token"}{" "}
                      {h.student_id ? `(${h.student_id})` : ""}
                    </p>
                    <p className="text-slate-400">
                      {formatDateTime(h.attempted_at)}
                      {h.failure_reason ? ` · ${h.failure_reason}` : ""}
                    </p>
                  </div>
                  <StatusBadge status={h.outcome} />
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
