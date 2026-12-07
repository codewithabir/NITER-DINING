import { useEffect, useState } from "react";
import { QrCode, RefreshCw, ShieldCheck, Clock } from "lucide-react";
import { studentApi } from "../../api/studentApi";
import {
  EmptyState,
  LoadingSpinner,
  StatusBadge,
} from "../../components/common/UIPrimitives";
import { formatDate, formatDateTime } from "../../utils/formatters";

export default function ActiveQRPage() {
  const [qrs, setQrs] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadQRs = async () => {
    setLoading(true);
    try {
      const data = await studentApi.getActiveQRs();
      setQrs(data.active_qrs || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadQRs();
  }, []);

  if (loading) return <LoadingSpinner label="Fetching your active QR tokens..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Active Meal QR Codes</h1>
          <p className="text-sm text-slate-500 mt-1">
            Present this one-time QR code at the dining counter for instant verification.
          </p>
        </div>
        <button onClick={loadQRs} className="btn-secondary">
          <RefreshCw className="h-4 w-4" />
          Refresh QR
        </button>
      </div>

      {qrs.length === 0 ? (
        <EmptyState
          icon={QrCode}
          title="No Active QR Codes"
          description="Once your Lunch or Dinner request is approved by the manager, your secure one-time QR code will appear here."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {qrs.map((qr) => (
            <div key={qr.token_id} className="card p-6 flex flex-col items-center text-center">
              <div className="w-full flex items-center justify-between mb-4">
                <div className="text-left">
                  <p className="text-xs font-semibold uppercase tracking-wider text-brand-700">
                    {qr.meal_type}
                  </p>
                  <p className="text-base font-bold text-slate-900">
                    {formatDate(qr.meal_date)}
                  </p>
                </div>
                <StatusBadge status="ACTIVE" label="One-Time Active" />
              </div>

              <div className="p-4 bg-white rounded-2xl border-2 border-brand-900/15 shadow-inner">
                <img
                  src={qr.qr_image}
                  alt={`QR Code for ${qr.meal_type} on ${qr.meal_date}`}
                  className="w-56 h-56 object-contain"
                />
              </div>

              <div className="mt-4 w-full space-y-2 text-xs text-slate-600 bg-slate-50 rounded-xl p-3.5 border border-slate-200">
                <div className="flex items-center justify-center gap-1.5 text-amber-700 font-medium">
                  <Clock className="h-3.5 w-3.5" />
                  <span>Expires: {formatDateTime(qr.expires_at)}</span>
                </div>
                <div className="flex items-center justify-center gap-1.5 text-emerald-700">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  <span>Opaque encrypted token — contains no personal info</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
