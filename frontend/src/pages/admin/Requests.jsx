import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useToast } from "../../components/Toast";

export default function Requests() {
  const toast = useToast();
  const [list, setList] = useState([]);
  const [status, setStatus] = useState("pending");
  const load = () => {
    const params = new URLSearchParams({ status });
    api.get(`/manager/meal-requests/?${params}`).then((r) => setList(r.data.results || r.data));
  };
  useEffect(() => { load(); }, [status]);

  const review = async (id, approve) => {
    const note = prompt("Note (optional)") || "";
    try {
      await api.post(`/manager/meal-requests/${id}/${approve ? "approve" : "reject"}/`, { note });
      toast(approve ? "Approved" : "Rejected", "success");
      load();
    } catch (err) { toast(err.response?.data?.detail || "Failed", "error"); }
  };
  const revoke = async (id) => {
    try { await api.post(`/manager/meal-requests/${id}/revoke_token/`); toast("Token revoked", "success"); load(); }
    catch (err) { toast("Failed", "error"); }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-display font-bold">Meal Requests</h2>
        <select className="input w-40" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="pending">Pending</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
          <option value="cancelled">Cancelled</option>
        </select>
      </div>
      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600">
            <tr><th className="p-3 text-left">Student</th><th className="p-3 text-left">Batch</th><th className="p-3 text-left">Date</th><th className="p-3 text-left">Meal</th><th className="p-3 text-left">Status</th><th className="p-3 text-left">Token</th><th className="p-3 text-left">Actions</th></tr>
          </thead>
          <tbody>
            {list.map((r) => (
              <tr key={r.id} className="border-t border-ink-100">
                <td className="p-3 font-semibold">{r.student_id}<div className="text-xs text-ink-400">{r.student_name}</div></td>
                <td className="p-3">{r.batch}</td>
                <td className="p-3">{r.meal_date}</td>
                <td className="p-3">{r.meal_type_name}</td>
                <td className="p-3"><span className="badge bg-ink-100 text-ink-700">{r.status}</span></td>
                <td className="p-3 text-xs text-ink-500">{r.token_status}</td>
                <td className="p-3 space-x-2">
                  {r.status === "pending" && <>
                    <button className="text-xs font-semibold text-brand-700" onClick={() => review(r.id, true)}>Approve</button>
                    <button className="text-xs font-semibold text-red-600" onClick={() => review(r.id, false)}>Reject</button>
                  </>}
                  {r.status === "approved" && r.token_status === "active" && (
                    <button className="text-xs font-semibold text-red-600" onClick={() => revoke(r.id)}>Revoke token</button>
                  )}
                </td>
              </tr>
            ))}
            {list.length === 0 && <tr><td colSpan={7} className="p-6 text-center text-ink-400">No requests.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
