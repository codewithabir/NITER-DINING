import React, { useEffect, useState } from "react";
import { api, money } from "../../lib/api";

export default function Wallet() {
  const [data, setData] = useState(null);
  useEffect(() => { api.get("/student/finance/").then((r) => setData(r.data)); }, []);

  if (!data) return <div className="text-ink-500">Loading…</div>;

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-display font-bold">Wallet & Finance</h2>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Balance</div><div className="text-2xl font-display font-bold mt-1">{money(data.balance)}</div></div>
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Total deposits</div><div className="text-2xl font-display font-bold mt-1">{money(data.total_deposits)}</div></div>
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Meal charges</div><div className="text-2xl font-display font-bold mt-1">{money(data.total_meal_charges)}</div></div>
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Monthly rate</div><div className="text-2xl font-display font-bold mt-1">৳{data.monthly_rate}</div></div>
      </div>

      <div className="card p-5">
        <h3 className="font-display font-bold mb-3">Monthly history</h3>
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600"><tr><th className="p-3 text-left">Period</th><th className="p-3 text-left">Meals</th><th className="p-3 text-left">Charge</th><th className="p-3 text-left">Rate</th></tr></thead>
          <tbody>
            {(data.history || []).map((h) => (
              <tr key={h.period} className="border-t border-ink-100">
                <td className="p-3">{h.period}</td><td className="p-3">{h.meals}</td><td className="p-3">{money(h.charge)}</td><td className="p-3">৳{h.rate}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card p-5">
        <h3 className="font-display font-bold mb-3">Transactions</h3>
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600"><tr><th className="p-3 text-left">Date</th><th className="p-3 text-left">Type</th><th className="p-3 text-left">Dir</th><th className="p-3 text-left">Amount</th><th className="p-3 text-left">Description</th></tr></thead>
          <tbody>
            {(data.transactions || []).map((t) => (
              <tr key={t.id} className="border-t border-ink-100">
                <td className="p-3 text-ink-500">{new Date(t.created_at).toLocaleDateString()}</td>
                <td className="p-3">{t.kind_display}</td>
                <td className="p-3">{t.direction}</td>
                <td className="p-3 font-semibold">{money(t.amount)}</td>
                <td className="p-3 text-ink-500">{t.description}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
