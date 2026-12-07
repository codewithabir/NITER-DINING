import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Users,
  Utensils,
  Sun,
  Moon,
  Receipt,
  Calculator,
  Wallet,
  TrendingUp,
  QrCode,
  ClipboardCheck,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  CartesianGrid,
} from "recharts";
import { adminApi } from "../../api/adminApi";
import { LoadingSpinner, StatCard } from "../../components/common/UIPrimitives";
import { formatBDT } from "../../utils/formatters";

const PIE_COLORS = ["#0f3d3e", "#d97706", "#2f807c", "#6366f1", "#e11d48", "#10b981", "#64748b"];

export default function AdminDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    adminApi
      .getDashboard()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading dining analytics..." />;
  if (!data) return null;

  const { kpis, charts } = data;
  const surplus = Number(kpis.monthly_surplus_or_deficit || 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Dining Operations Dashboard</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Real-time overview of students, confirmed meals, bazar expenses, and financial health.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/admin/meal-requests" className="btn-secondary">
            <ClipboardCheck className="h-4 w-4" />
            Pending Requests ({kpis.pending_requests})
          </Link>
          <Link to="/scanner" className="btn-primary">
            <QrCode className="h-4 w-4" />
            Open QR Scanner
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Registered / Active Students"
          value={`${kpis.active_students} / ${kpis.total_students}`}
          subtitle="Active dining members"
          icon={Users}
          accent="brand"
        />
        <StatCard
          title="Today's Confirmed Meals"
          value={kpis.today_lunch_count + kpis.today_dinner_count}
          subtitle={`${kpis.today_lunch_count} Lunch · ${kpis.today_dinner_count} Dinner`}
          icon={Utensils}
          accent="emerald"
        />
        <StatCard
          title="Meals This Month"
          value={kpis.total_meals_this_month}
          subtitle={`Current Meal Rate: ${formatBDT(kpis.current_meal_rate)}`}
          icon={Calculator}
          accent="indigo"
        />
        <StatCard
          title="Monthly Expenses"
          value={formatBDT(kpis.current_month_expense)}
          subtitle={`Today's Bazar: ${formatBDT(kpis.today_bazar_expense)}`}
          icon={Receipt}
          accent="amber"
        />
        <StatCard
          title="Today's Lunch"
          value={kpis.today_lunch_count}
          subtitle="Verified lunch meals"
          icon={Sun}
          accent="amber"
        />
        <StatCard
          title="Today's Dinner"
          value={kpis.today_dinner_count}
          subtitle="Verified dinner meals"
          icon={Moon}
          accent="indigo"
        />
        <StatCard
          title="Monthly Student Deposits"
          value={formatBDT(kpis.total_student_deposits)}
          subtitle="Prepaid student funds (liability)"
          icon={Wallet}
          accent="brand"
        />
        <StatCard
          title="Monthly Surplus / Deficit"
          value={formatBDT(surplus)}
          subtitle="Allocated charges − total expenses"
          icon={TrendingUp}
          accent={surplus >= 0 ? "emerald" : "rose"}
        />
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <h2 className="text-base font-bold text-slate-900 mb-4">
            Daily Meal Consumption (Last 14 Days)
          </h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.daily_meals}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="lunch" name="Lunch" fill="#0f3d3e" radius={[4, 4, 0, 0]} />
                <Bar dataKey="dinner" name="Dinner" fill="#d97706" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-6">
          <h2 className="text-base font-bold text-slate-900 mb-4">
            6-Month Dining Expenses &amp; Deposits Trend
          </h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={charts.monthly_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="expenses"
                  name="Expenses (৳)"
                  stroke="#e11d48"
                  strokeWidth={2.5}
                />
                <Line
                  type="monotone"
                  dataKey="deposits"
                  name="Deposits (৳)"
                  stroke="#0f3d3e"
                  strokeWidth={2.5}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-6">
          <h2 className="text-base font-bold text-slate-900 mb-4">
            Lunch vs Dinner Comparison (This Month)
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.lunch_vs_dinner}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={85}
                  label
                >
                  {charts.lunch_vs_dinner.map((_, i) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-6">
          <h2 className="text-base font-bold text-slate-900 mb-4">
            Expense Category Distribution (This Month)
          </h2>
          {charts.expense_distribution.length === 0 ? (
            <p className="text-sm text-slate-400 py-20 text-center">
              No expenses recorded for this month yet.
            </p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={charts.expense_distribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={85}
                    label
                  >
                    {charts.expense_distribution.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(v) => formatBDT(v)} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
