import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Utensils,
  Sun,
  Moon,
  Wallet,
  ArrowDownCircle,
  Receipt,
  QrCode,
  Megaphone,
  CalendarPlus,
} from "lucide-react";
import { studentApi } from "../../api/studentApi";
import {
  LoadingSpinner,
  StatCard,
  StatusBadge,
} from "../../components/common/UIPrimitives";
import { formatBDT, formatDate } from "../../utils/formatters";

export default function StudentDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    studentApi
      .getDashboard()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading your dining dashboard..." />;
  if (!data) {
    return (
      <div className="card p-6 text-rose-600">
        Unable to load student dashboard. Please refresh.
      </div>
    );
  }

  const { student, current_month, financial, today_status, upcoming_menus, announcements } =
    data;

  return (
    <div className="space-y-6">
      {/* Header Hero */}
      <div className="card p-6 bg-gradient-to-r from-brand-900 to-brand-800 text-white border-0 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-wider text-brand-200 font-semibold">
            {student.batch_name} &middot; {student.hall_name}
            {student.room_number ? ` (Room ${student.room_number})` : ""}
          </p>
          <h1 className="mt-1 text-2xl font-bold">{student.full_name}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
            <span className="rounded-md bg-white/15 px-2.5 py-1 font-mono">
              ID: {student.student_id}
            </span>
            <span
              className={`rounded-md px-2.5 py-1 font-semibold ${
                student.dining_active
                  ? "bg-emerald-400/20 text-emerald-200"
                  : "bg-rose-400/20 text-rose-200"
              }`}
            >
              {student.dining_active ? "Dining Active" : "Dining Inactive"}
            </span>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/student/requests"
            className="inline-flex items-center gap-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold px-4 py-2.5 text-sm transition"
          >
            <CalendarPlus className="h-4 w-4" />
            Request Meal
          </Link>
          <Link
            to="/student/qr"
            className="inline-flex items-center gap-2 rounded-lg bg-white/15 hover:bg-white/25 text-white font-semibold px-4 py-2.5 text-sm transition"
          >
            <QrCode className="h-4 w-4" />
            Show Active QR
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Current Balance"
          value={formatBDT(financial.current_balance)}
          subtitle={`Rate: ${formatBDT(financial.current_month_meal_rate)}/meal`}
          icon={Wallet}
          accent={Number(financial.current_balance) >= 0 ? "emerald" : "rose"}
        />
        <StatCard
          title="Meals This Month"
          value={current_month.total_meals}
          subtitle={`${current_month.lunch_count} Lunch · ${current_month.dinner_count} Dinner`}
          icon={Utensils}
          accent="brand"
        />
        <StatCard
          title="Total Deposits"
          value={formatBDT(financial.total_deposits)}
          subtitle="Prepaid dining funds"
          icon={ArrowDownCircle}
          accent="indigo"
        />
        <StatCard
          title="Total Meal Charges"
          value={formatBDT(financial.total_meal_charges)}
          subtitle={`Est. this month: ${formatBDT(financial.current_month_estimated_charge)}`}
          icon={Receipt}
          accent="amber"
        />
      </div>

      {/* Today's Status & Announcements */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900">Today&apos;s Meal Status</h2>
          {[
            { key: "lunch", label: "Today's Lunch", icon: Sun },
            { key: "dinner", label: "Today's Dinner", icon: Moon },
          ].map(({ key, label, icon: Icon }) => {
            const slot = today_status[key];
            return (
              <div
                key={key}
                className="flex items-center justify-between rounded-xl border border-slate-200 p-4"
              >
                <div className="flex items-center gap-3">
                  <div className="h-9 w-9 rounded-lg bg-brand-50 text-brand-800 flex items-center justify-center">
                    <Icon className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-slate-900">{label}</p>
                    <p className="text-xs text-slate-500">
                      {slot?.confirmed
                        ? "Meal Verified & Confirmed"
                        : slot?.request_status
                        ? `Request ${slot.request_status}`
                        : "Not requested"}
                    </p>
                  </div>
                </div>
                <StatusBadge
                  status={
                    slot?.confirmed
                      ? "SUCCESS"
                      : slot?.request_status || "CANCELLED"
                  }
                  label={
                    slot?.confirmed
                      ? "Confirmed"
                      : slot?.request_status || "None"
                  }
                />
              </div>
            );
          })}
        </div>

        {/* Upcoming Menus */}
        <div className="card p-6 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-slate-900">Upcoming Published Menus</h2>
            <Link
              to="/student/menu"
              className="text-xs font-semibold text-brand-700 hover:underline"
            >
              View full menu &rarr;
            </Link>
          </div>
          {upcoming_menus.length === 0 ? (
            <p className="text-sm text-slate-500 py-6 text-center">
              No upcoming menus published yet.
            </p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {upcoming_menus.map((menu) => (
                <div
                  key={menu.id}
                  className="rounded-xl border border-slate-200 p-4 bg-slate-50/50"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-brand-800 uppercase">
                      {menu.meal_type_name}
                    </span>
                    <span className="text-xs text-slate-500">
                      {formatDate(menu.meal_date)}
                    </span>
                  </div>
                  {menu.title && (
                    <p className="mt-1 text-sm font-bold text-slate-900">{menu.title}</p>
                  )}
                  <ul className="mt-2 space-y-1 text-xs text-slate-600">
                    {menu.items.map((item) => (
                      <li key={item.id} className="flex items-start gap-1.5">
                        <span className="text-amber-500 font-bold">&bull;</span>
                        <span>{item.item_name}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Announcements */}
      {announcements.length > 0 && (
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-4">
            <Megaphone className="h-5 w-5 text-amber-500" />
            <h2 className="text-base font-bold text-slate-900">
              Dining Announcements
            </h2>
          </div>
          <div className="space-y-3">
            {announcements.map((a) => (
              <div
                key={a.id}
                className="rounded-xl border border-slate-200 p-4 flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-sm font-bold text-slate-900">{a.title}</h3>
                    {a.priority !== "NORMAL" && (
                      <StatusBadge
                        status={a.priority === "URGENT" ? "REJECTED" : "PENDING"}
                        label={a.priority}
                      />
                    )}
                  </div>
                  <p className="mt-1 text-sm text-slate-600">{a.body}</p>
                </div>
                <span className="text-xs text-slate-400 shrink-0">
                  {formatDate(a.created_at)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
