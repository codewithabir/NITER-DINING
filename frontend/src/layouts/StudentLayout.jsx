import { Outlet, Link, useLocation } from "react-router-dom";
import {
  UtensilsCrossed,
  LayoutDashboard,
  BookOpen,
  CalendarPlus,
  QrCode,
  History,
  Wallet,
  LogOut,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const navItems = [
  { to: "/student", label: "Dashboard", icon: LayoutDashboard },
  { to: "/student/menu", label: "Menus", icon: BookOpen },
  { to: "/student/requests", label: "Meal Requests", icon: CalendarPlus },
  { to: "/student/qr", label: "Active QR", icon: QrCode },
  { to: "/student/history", label: "Meal History", icon: History },
  { to: "/student/finance", label: "Finances", icon: Wallet },
];

export default function StudentLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <header className="sticky top-0 z-30 bg-brand-900 text-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <Link to="/student" className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-lg bg-white/10 flex items-center justify-center">
              <UtensilsCrossed className="h-5 w-5 text-amber-400" />
            </div>
            <div>
              <span className="font-bold tracking-tight text-base">NITER DINING</span>
              <span className="block text-[11px] text-brand-200 leading-none">
                Student Portal
              </span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-1">
            {navItems.map(({ to, label, icon: Icon }) => {
              const active = location.pathname === to;
              return (
                <Link
                  key={to}
                  to={to}
                  className={`flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition ${
                    active
                      ? "bg-white/15 text-white"
                      : "text-brand-100 hover:bg-white/10 hover:text-white"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </Link>
              );
            })}
          </nav>

          <div className="flex items-center gap-3">
            <div className="hidden sm:block text-right">
              <p className="text-sm font-medium leading-tight">{user?.full_name}</p>
              <p className="text-xs text-brand-200">
                {user?.student_profile?.student_id || user?.username}
              </p>
            </div>
            <button
              onClick={logout}
              className="inline-flex items-center gap-1.5 rounded-lg bg-white/10 px-3 py-2 text-xs font-medium text-white hover:bg-white/20 transition"
            >
              <LogOut className="h-4 w-4" />
              <span className="hidden sm:inline">Logout</span>
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 pb-24 md:pb-8">
        <Outlet />
      </main>

      {/* Mobile Bottom Navigation */}
      <nav className="md:hidden fixed bottom-0 inset-x-0 z-30 bg-white border-t border-slate-200 flex justify-around py-2 px-1">
        {navItems.slice(0, 5).map(({ to, label, icon: Icon }) => {
          const active = location.pathname === to;
          return (
            <Link
              key={to}
              to={to}
              className={`flex flex-col items-center gap-0.5 px-2 py-1 text-[11px] font-medium ${
                active ? "text-brand-900" : "text-slate-500"
              }`}
            >
              <Icon className="h-5 w-5" />
              <span>{label.split(" ")[0]}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
