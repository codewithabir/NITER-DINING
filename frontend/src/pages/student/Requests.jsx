import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useToast } from "../../components/Toast";
import { fmtDate } from "../../lib/api";

export default function Requests() {
  const toast = useToast();
  const [list, setList] = useState([]);
  const [mealType, setMealType] = useState("LUNCH");
  const [date, setDate] = useState("");
  const [loading, setLoading] = useState(false);

  const load = () => api.get("/student/meal-requests/").then((r) => setList(r.data));
  useEffect(() => { load(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    if (!date) { toast("Select a date", "error"); return; }
    setLoading(true);
    try {
      await api.post("/student/meal-requests/", { meal_date: date, meal_type: mealType });
      toast("Meal request submitted", "success");
      setDate("");
      load();
    } catch (err) {
      toast(err.response?.data?.detail || "Failed", "error");
    } finally {
      setLoading(false);
    }
  };

  const cancel = async (id) => {
    try {
      await api.post(`/student/meal-requests/${id}/cancel/`);
      toast("Request cancelled", "success");
      load();
    } catch (err) {
      toast(err.response?.data?.detail || "Failed", "error");
    }
  };

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-display font-bold">Meal Requests</h2>

      <form onSubmit={submit} className="card p-5 grid sm:grid-cols-3 gap-3 items-end">
        <div>
          <label className="label">Meal type</label>
          <select className="input" value={mealType} onChange={(e) => setMealType(e.target.value)}>
            <option value="LUNCH">Lunch</option>
            <option value="DINNER">Dinner</option>
          </select>
        </div>
        <div>
          <label className="label">Date</label>
          <input type="date" className="input" value={date} onChange={(e) => setDate(e.target.value)} required />
        </div>
        <button className="btn-primary" disabled={loading}>{loading ? "Submitting…" : "Request meal"}</button>
      </form>

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600">
            <tr>
              <th className="text-left p-3">Date</th>
              <th className="text-left p-3">Meal</th>
              <th className="text-left p-3">Status</th>
              <th className="text-left p-3">Requested</th>
              <th className="text-left p-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {list.map((r) => (
              <tr key={r.id} className="border-t border-ink-100">
                <td className="p-3">{r.meal_date}</td>
                <td className="p-3">{r.meal_type_name}</td>
                <td className="p-3"><span className="badge bg-ink-100 text-ink-700">{r.status}</span></td>
                <td className="p-3 text-ink-500">{new Date(r.requested_at).toLocaleString()}</td>
                <td className="p-3">
                  {r.can_cancel && <button className="text-red-600 text-xs font-semibold" onClick={() => cancel(r.id)}>Cancel</button>}
                </td>
              </tr>
            ))}
            {list.length === 0 && <tr><td colSpan={5} className="p-6 text-center text-ink-400">No requests yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
