import { useEffect, useState } from "react";
import { BookOpen, Sun, Moon } from "lucide-react";
import { studentApi } from "../../api/studentApi";
import {
  EmptyState,
  LoadingSpinner,
  StatusBadge,
} from "../../components/common/UIPrimitives";
import { formatDate, getTodayISO, getTomorrowISO } from "../../utils/formatters";

export default function StudentMenuPage() {
  const [menus, setMenus] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    studentApi
      .getMenus()
      .then(setMenus)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading dining menus..." />;

  const today = getTodayISO();
  const tomorrow = getTomorrowISO();

  // Group menus by date
  const grouped = menus.reduce((acc, m) => {
    acc[m.meal_date] = acc[m.meal_date] || {};
    acc[m.meal_date][m.meal_type_code] = m;
    return acc;
  }, {});

  const dates = Array.from(new Set([today, tomorrow, ...Object.keys(grouped)])).sort();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Daily &amp; Upcoming Menus</h1>
        <p className="text-sm text-slate-500 mt-1">
          Lunch and Dinner menus published by the NITER Dining Hall.
        </p>
      </div>

      {menus.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="No Menus Published Yet"
          description="Upcoming Lunch and Dinner menus will appear here as soon as the Dining Manager publishes them."
        />
      ) : (
        <div className="space-y-5">
          {dates.map((dateStr) => {
            const slots = grouped[dateStr] || {};
            const dayTag =
              dateStr === today
                ? "Today"
                : dateStr === tomorrow
                ? "Tomorrow"
                : null;
            return (
              <div key={dateStr} className="card p-5">
                <div className="flex items-center gap-2 mb-4">
                  <h2 className="text-base font-bold text-slate-900">
                    {formatDate(dateStr)}
                  </h2>
                  {dayTag && (
                    <span className="rounded-full bg-brand-100 text-brand-900 px-2.5 py-0.5 text-xs font-semibold">
                      {dayTag}
                    </span>
                  )}
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {[
                    { code: "LUNCH", label: "Lunch Menu", icon: Sun },
                    { code: "DINNER", label: "Dinner Menu", icon: Moon },
                  ].map(({ code, label, icon: Icon }) => {
                    const menu = slots[code];
                    return (
                      <div
                        key={code}
                        className="rounded-xl border border-slate-200 p-4 bg-slate-50/40"
                      >
                        <div className="flex items-center justify-between mb-3">
                          <div className="flex items-center gap-2">
                            <Icon className="h-4 w-4 text-brand-700" />
                            <span className="font-semibold text-sm text-slate-900">
                              {label}
                            </span>
                          </div>
                          <StatusBadge
                            status={menu ? "APPROVED" : "CANCELLED"}
                            label={menu ? "Published" : "Unavailable"}
                          />
                        </div>

                        {menu ? (
                          <div>
                            {menu.title && (
                              <p className="text-sm font-semibold text-brand-900 mb-2">
                                {menu.title}
                              </p>
                            )}
                            <ul className="space-y-1.5">
                              {menu.items.map((item) => (
                                <li
                                  key={item.id}
                                  className="text-sm text-slate-700 flex items-start gap-2"
                                >
                                  <span className="text-amber-500 font-bold">&bull;</span>
                                  <div>
                                    <span className="font-medium">{item.item_name}</span>
                                    {item.description && (
                                      <p className="text-xs text-slate-500">
                                        {item.description}
                                      </p>
                                    )}
                                  </div>
                                </li>
                              ))}
                            </ul>
                            {menu.notes && (
                              <p className="mt-3 text-xs text-slate-500 italic border-t border-slate-200 pt-2">
                                Note: {menu.notes}
                              </p>
                            )}
                          </div>
                        ) : (
                          <p className="text-xs text-slate-400 py-4">
                            Menu has not been published for this slot yet.
                          </p>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
