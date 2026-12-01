import React, { useEffect, useState } from "react";
import { api, money } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { UtensilsCrossed, Wallet as WalletIcon, Calendar } from "lucide-react";

function Stat({ label, value, sub }) {
  return (
    <div className="card p-5">
      <div className="text-xs font-semibold text-ink-500 uppercase tracking-wide">{label}</div>
      <div className="text-2xl font-display font-bold mt-1">{value}</div>
      {sub && <div className="text-xs text-ink-400 mt-1">{sub}</div>}
    </div>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    api.get("/student/dashboard/").then((r) => setData(r.data)).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-ink-500">Loading dashboard…</div>;
  if (!data) return null;
  const { student, meals, finance, today_status, upcoming_menus, upcoming_requests, announcements } = data;

  return (
    <div className="space-y-6">
      <div className="card p-6 flex flex-col sm:flex-row sm:items-center gap-4">
        <div className="w-14 h-14 rounded-2xl bg-brand-700 text-white flex items-center justify-center font-display font-bold text-xl">{student.full_name[0]}</div>
        <div className="flex-1">
          <div className="font-display font-bold text-xl">{student.full_name}</div>
          <div className="text-sm text-ink-500">{student.student_id} · {student.batch} · {student.department}</div>
        </div>
        <div className={`badge ${student.dining_active ? "bg-brand-100 text-brand-700" : "bg-red-100 text-red-700"}`}>
          {student.dining_active ? "Dining active" : "Dining inactive"}
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Stat label="Meals this month" value={meals.month_total} sub={`Lunch ${meals.lunch} · Dinner ${meals.dinner}`} />
        <Stat label="Current balance" value={money(finance.balance)} />
        <Stat label="Total deposits" value={money(finance.total_deposits)} />
        <Stat label="Meal charges" value={money(finance.total_meal_charges)} sub={`Rate ৳${finance.monthly_rate}`} />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h3 className="font-display font-bold mb-3">Today's status</h3>
          <div className="space-y-2">
            <div className="flex justify-between items-center p-3 rounded-xl bg-ink-50">
              <span className="font-medium">Lunch</span>
              <span className={`badge ${today_status.lunch === "confirmed" ? "bg-brand-100 text-brand-700" : "bg-ink-200 text-ink-600"}`}>{today_status.lunch}</span>
            </div>
            <div className="flex justify-between items-center p-3 rounded-xl bg-ink-50">
              <span className="font-medium">Dinner</span>
              <span className={`badge ${today_status.dinner === "confirmed" ? "bg-brand-100 text-brand-700" : "bg-ink-200 text-ink-600"}`}>{today_status.dinner}</span>
            </div>
          </div>
          <div className="mt-4 text-sm text-ink-500">Monthly charge (est.): <span className="font-semibold text-ink-800">{money(finance.monthly_charge)}</span></div>
        </div>

        <div className="card p-5">
          <h3 className="font-display font-bold mb-3">Upcoming menus</h3>
          <div className="space-y-3">
            {upcoming_menus.length === 0 && <div className="text-sm text-ink-400">No published menus.</div>}
            {upcoming_menus.slice(0, 4).map((m) => (
              <div key={m.id} className="p-3 rounded-xl bg-ink-50">
                <div className="flex justify-between text-sm font-semibold">
                  <span>{m.date}</span>
                  <span className="text-brand-700">{m.meal_type.name}</span>
                </div>
                <div className="text-xs text-ink-500 mt-1">{m.items.map((i) => i.name).join(", ") || "No items"}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {announcements.length > 0 && (
        <div className="card p-5">
          <h3 className="font-display font-bold mb-3">Announcements</h3>
          <div className="space-y-2">
            {announcements.map((a) => (
              <div key={a.id} className="p-3 rounded-xl bg-accent-50 border border-accent-200">
                <div className="font-semibold text-sm">{a.title}</div>
                <div className="text-xs text-ink-600 mt-1">{a.body}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
