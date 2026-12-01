import React, { useEffect, useState } from "react";
import { api, money } from "../../lib/api";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";

const COLORS = ["#0f5132", "#1f835d", "#3fa07a", "#73be9f", "#a9d7c3", "#f5b84a"];

export default function Dashboard() {
  const [data, setData] = useState(null);
  useEffect(() => { api.get("/manager/dashboard/").then((r) => setData(r.data)); }, []);
  if (!data) return <div className="text-ink-500">Loading…</div>;

  const daily = (data.charts?.daily || []).slice(-14);

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-display font-bold">Admin Dashboard</h2>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Students</div><div className="text-2xl font-display font-bold mt-1">{data.total_students}</div><div className="text-xs text-ink-400">{data.active_dining_students} active</div></div>
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Today's meals</div><div className="text-2xl font-display font-bold mt-1">{data.today_lunch + data.today_dinner}</div><div className="text-xs text-ink-400">Lunch {data.today_lunch} · Dinner {data.today_dinner}</div></div>
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Meals this month</div><div className="text-2xl font-display font-bold mt-1">{data.meals_this_month}</div></div>
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Meal rate</div><div className="text-2xl font-display font-bold mt-1">৳{data.meal_rate}</div></div>
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Month expenses</div><div className="text-2xl font-display font-bold mt-1">{money(data.month_expenses)}</div></div>
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Total deposits</div><div className="text-2xl font-display font-bold mt-1">{money(data.total_deposits)}</div></div>
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Month surplus</div><div className="text-2xl font-display font-bold mt-1">{money(data.month_surplus)}</div></div>
        <div className="card p-5"><div className="text-xs text-ink-500 uppercase">Pending requests</div><div className="text-2xl font-display font-bold mt-1">{data.pending_requests}</div></div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h3 className="font-display font-bold mb-3">Daily meal consumption (14d)</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={daily}>
              <XAxis dataKey="date" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip />
              <Bar dataKey="LUNCH" stackId="a" fill="#0f5132" />
              <Bar dataKey="DINNER" stackId="a" fill="#f5b84a" />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="card p-5">
          <h3 className="font-display font-bold mb-3">Expense categories (this month)</h3>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={data.financial_charts?.expense_categories || []} dataKey="total" nameKey="category" outerRadius={90} label>
                {(data.financial_charts?.expense_categories || []).map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
