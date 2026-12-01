import React, { useEffect, useState } from "react";
import { api, money } from "../../lib/api";
import { useToast } from "../../components/Toast";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";

export default function Reports() {
  const toast = useToast();
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [data, setData] = useState(null);
  const load = () => api.get(`/admin/financial-reports/?year=${year}&month=${month}`).then((r) => setData(r.data));
  useEffect(() => { load(); }, [year, month]);

  const finalize = async () => {
    try {
      await api.post("/admin/financial-reports/finalize/", { year, month });
      toast("Month finalized", "success");
      load();
    } catch (err) { toast(err.response?.data?.detail || "Failed", "error"); }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-display font-bold">Financial Reports</h2>
        <div className="flex gap-2">
          <input type="number" className="input w-24" value={year} onChange={(e) => setYear(Number(e.target.value))} />
          <input type="number" className="input w-20" value={month} onChange={(e) => setMonth(Number(e.target.value))} />
          <button className="btn-primary" onClick={finalize}>Finalize month</button>
        </div>
      </div>
      {data && (
        <>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Confirmed meals</div><div className="text-2xl font-display font-bold mt-1">{data.total_confirmed_meals}</div><div className="text-xs text-ink-400">Lunch {data.total_lunch_meals} · Dinner {data.total_dinner_meals}</div></div>
            <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Total expenses</div><div className="text-2xl font-display font-bold mt-1">{money(data.total_expenses)}</div></div>
            <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Meal rate</div><div className="text-2xl font-display font-bold mt-1">৳{data.meal_rate}</div></div>
            <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Allocated charges</div><div className="text-2xl font-display font-bold mt-1">{money(data.total_meal_charges)}</div></div>
            <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Deposits</div><div className="text-2xl font-display font-bold mt-1">{money(data.total_deposits)}</div></div>
            <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Surplus/Deficit</div><div className="text-2xl font-display font-bold mt-1">{money(data.surplus)}</div></div>
            <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Finalized</div><div className="text-2xl font-display font-bold mt-1">{data.finalized ? "Yes" : "No"}</div></div>
          </div>
          <div className="card p-5">
            <h3 className="font-display font-bold mb-3">Monthly financial trend</h3>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={data.charts?.monthly_financials || []}>
                <XAxis dataKey="period" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="expenses" fill="#0f5132" />
                <Bar dataKey="allocated" fill="#f5b84a" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </div>
  );
}
