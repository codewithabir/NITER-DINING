import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useToast } from "../../components/Toast";

export default function Qr() {
  const toast = useToast();
  const [requests, setRequests] = useState([]);
  const [selected, setSelected] = useState(null);
  const [qr, setQr] = useState(null);
  const [loading, setLoading] = useState(false);

  const load = () => api.get("/student/active-qr/").then((r) => setRequests(r.data));
  useEffect(() => { load(); }, []);

  const issue = async (id) => {
    setLoading(true);
    try {
      const { data } = await api.post(`/student/meal-requests/${id}/qr/`);
      setQr(data);
      setSelected(id);
      toast("QR code generated", "success");
    } catch (err) {
      toast(err.response?.data?.detail || "Failed", "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-xl mx-auto">
      <h2 className="text-2xl font-display font-bold">My Meal QR</h2>
      <div className="card p-5">
        <p className="text-sm text-ink-500 mb-4">Select an approved meal to generate a one-time QR code. The code expires when the service window closes.</p>
        <div className="space-y-2">
          {requests.length === 0 && <div className="text-ink-400 text-sm">No approved upcoming meals.</div>}
          {requests.map((r) => (
            <button key={r.request_id} onClick={() => issue(r.request_id)}
              className={`w-full text-left p-3 rounded-xl border transition ${selected === r.request_id ? "border-brand-500 bg-brand-50" : "border-ink-200 hover:bg-ink-50"}`}>
              <div className="flex justify-between">
                <span className="font-semibold">{r.meal_date} · {r.meal_type_name}</span>
                <span className="badge bg-ink-100 text-ink-600">{r.token_status}</span>
              </div>
            </button>
          ))}
        </div>
      </div>

      {qr && (
        <div className="card p-6 text-center">
          <img src={qr.qr_data_url} alt="Meal QR" className="mx-auto w-64 h-64" />
          <div className="mt-3 text-sm text-ink-600">Expires at {new Date(qr.expires_at).toLocaleString()}</div>
          <div className="text-xs text-ink-400 mt-1">Show this code at the dining counter. It can only be used once.</div>
        </div>
      )}
      {loading && <div className="text-center text-ink-500">Generating…</div>}
    </div>
  );
}
