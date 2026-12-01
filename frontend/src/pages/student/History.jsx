import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";

export default function History() {
  const [list, setList] = useState([]);
  const [month, setMonth] = useState("");
  useEffect(() => {
    const q = month ? `?month=${month}` : "";
    api.get(`/student/meal-history/${q}`).then((r) => setList(r.data));
  }, [month]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-display font-bold">Meal History</h2>
        <input type="month" className="input w-auto" value={month} onChange={(e) => setMonth(e.target.value)} />
      </div>
      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600">
            <tr><th className="p-3 text-left">Date</th><th className="p-3 text-left">Meal</th><th className="p-3 text-left">Method</th><th className="p-3 text-left">Verified at</th><th className="p-3 text-left">By</th></tr>
          </thead>
          <tbody>
            {list.map((r) => (
              <tr key={r.id} className="border-t border-ink-100">
                <td className="p-3">{r.meal_date}</td>
                <td className="p-3">{r.meal_type_name}</td>
                <td className="p-3"><span className="badge bg-ink-100 text-ink-700">{r.method}</span></td>
                <td className="p-3 text-ink-500">{new Date(r.verified_at).toLocaleString()}</td>
                <td className="p-3 text-ink-500">{r.verified_by_name}</td>
              </tr>
            ))}
            {list.length === 0 && <tr><td colSpan={5} className="p-6 text-center text-ink-400">No meals yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
