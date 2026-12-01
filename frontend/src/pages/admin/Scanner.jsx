import React, { useEffect, useRef, useState } from "react";
import { Html5Qrcode } from "html5-qrcode";
import { api } from "../../lib/api";
import { useToast } from "../../components/Toast";

export default function Scanner() {
  const toast = useToast();
  const [cameras, setCameras] = useState([]);
  const [cameraId, setCameraId] = useState(null);
  const [scanning, setScanning] = useState(false);
  const [result, setResult] = useState(null);
  const [recent, setRecent] = useState([]);
  const scannerRef = useRef(null);
  const lastRef = useRef(0);

  useEffect(() => {
    Html5Qrcode.getCameras().then((cams) => {
      setCameras(cams || []);
      if (cams && cams.length) setCameraId(cams[cams.length - 1].id);
    }).catch(() => toast("Camera access failed", "error"));
    return () => stop();
  }, []);

  const start = async () => {
    if (!cameraId) return;
    const scanner = new Html5Qrcode("qr-reader");
    scannerRef.current = scanner;
    setScanning(true);
    await scanner.start(
      cameraId,
      { fps: 10, qrbox: { width: 250, height: 250 } },
      async (decoded) => {
        const now = Date.now();
        if (now - lastRef.current < 2500) return;
        lastRef.current = now;
        try {
          const { data } = await api.post("/manager/verify-qr/", { token: decoded });
          setResult({ ok: true, data });
          setRecent((r) => [{ ok: true, msg: `${data.student.full_name} · ${data.meal.meal_type_name}`, time: new Date() }, ...r].slice(0, 8));
          toast("Meal confirmed", "success");
        } catch (err) {
          const msg = err.response?.data?.detail || "Invalid QR";
          setResult({ ok: false, msg });
          setRecent((r) => [{ ok: false, msg, time: new Date() }, ...r].slice(0, 8));
          toast(msg, "error");
        }
      },
      () => {}
    );
  };

  const stop = async () => {
    if (scannerRef.current) {
      try { await scannerRef.current.stop(); } catch {}
      scannerRef.current = null;
    }
    setScanning(false);
  };

  const switchCam = async () => {
    if (cameras.length < 2) return;
    await stop();
    const idx = cameras.findIndex((c) => c.id === cameraId);
    setCameraId(cameras[(idx + 1) % cameras.length].id);
  };

  useEffect(() => { if (cameraId && scanning) { stop().then(start); } }, [cameraId]);

  return (
    <div className="space-y-4 max-w-md mx-auto">
      <h2 className="text-2xl font-display font-bold">QR Scanner</h2>
      <div className="card p-4">
        <div id="qr-reader" className="w-full aspect-square bg-black rounded-xl overflow-hidden" />
        <div className="flex gap-2 mt-4">
          {!scanning ? (
            <button className="btn-primary flex-1" onClick={start} disabled={!cameraId}>Start scanning</button>
          ) : (
            <button className="btn-danger flex-1" onClick={stop}>Stop</button>
          )}
          <button className="btn-secondary" onClick={switchCam} disabled={cameras.length < 2}>Switch camera</button>
        </div>
        <div className="text-xs text-ink-400 mt-2">Cameras: {cameras.length}</div>
      </div>

      {result && (
        <div className={`card p-5 ${result.ok ? "border-brand-300" : "border-red-300"}`}>
          {result.ok ? (
            <div>
              <div className="font-display font-bold text-brand-700">Verified ✓</div>
              <div className="text-sm mt-1">{result.data.student.full_name} ({result.data.student.student_id})</div>
              <div className="text-sm text-ink-500">{result.data.student.batch} · {result.data.meal.meal_type_name} · {result.data.meal.meal_date}</div>
            </div>
          ) : (
            <div className="text-red-600 font-semibold">{result.msg}</div>
          )}
        </div>
      )}

      <div className="card p-4">
        <div className="text-sm font-semibold mb-2">Recent scans</div>
        <div className="space-y-1">
          {recent.map((r, i) => (
            <div key={i} className="text-xs flex justify-between">
              <span className={r.ok ? "text-brand-700" : "text-red-600"}>{r.msg}</span>
              <span className="text-ink-400">{r.time.toLocaleTimeString()}</span>
            </div>
          ))}
          {recent.length === 0 && <div className="text-xs text-ink-400">No scans yet.</div>}
        </div>
      </div>
    </div>
  );
}
