import { useState } from "react";
import { Outlet, Link, useLocation } from "react-router-dom";
import {
  UtensilsCrossed,
  LayoutDashboard,
  Users,
  Layers,
  BookOpen,
  ClipboardCheck,
  QrCode,
  Edit3,
  Banknote,
  Receipt,
  BarChart3,
  ShieldAlert,
  Settings,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { ROLES } from "../utils/constants";

const allNavItems = [
  { to: "/admin", label: "Dashboard", icon: LayoutDashboard, roles: [ROLES.SUPER_ADMIN, ROLES.DINING_MANAGER, ROLES.ACCOUNTANT, ROLES.MEAL_MANAGER] },
  { to: "/admin/students", label: "Students", icon: Users, roles: [ROLES.SUPER_ADMIN, ROLES.DINING_MANAGER, ROLES.ACCOUNTANT, ROLES.MEAL_MANAGER] },
  { to: "/admin/batches", label: "Batches", icon: Layers, roles: [ROLES.SUPER_ADMIN, ROLES.DINING_MANAGER] },
  { to: "/admin/menus", label: "Menus", icon: BookOpen, roles: [ROLES.SUPER_ADMIN, ROLES.DINING_MANAGER, ROLES.MEAL_MANAGER] },
  { to: "/admin/meal-requests", label: "Meal Requests", icon: ClipboardCheck, roles: [ROLES.SUPER_ADMIN, ROLES.DINING_MANAGER, ROLES.MEAL_MANAGER] },
  { to: "/scanner", label: "QR Scanner", icon: QrCode, roles: [ROLES.SUPER_ADMIN, ROLES.DINING_MANAGER, ROLES.MEAL_MANAGER] },
  { to: "/admin/manual-meal", label: "Manual Entry", icon: Edit3, roles: [ROLES.SUPER_ADMIN, ROLES.DINING_MANAGER, ROLES.MEAL_MANAGER] },
  { to: "/admin/deposits", label: "Deposits", icon: Banknote, roles: [ROLES.SUPER_ADMIN, ROLES.ACCOUNTANT] },
  { to: "/admin/expenses", label: "Bazar & Expenses", icon: Receipt, roles: [ROLES.SUPER_ADMIN, ROLES.ACCOUNTANT] },
  { to: "/admin/reports", label: "Financial Reports", icon: BarChart3, roles: [ROLES.SUPER_ADMIN, ROLES.ACCOUNTANT, ROLES.DINING_MANAGER] },
  { to: "/admin/audit-logs", label: "Audit Logs", icon: ShieldAlert, roles: [ROLES.SUPER_ADMIN, ROLES.ACCOUNTANT, ROLES.DINING_MANAGER] },
  { to: "/admin/settings", label: "Settings", icon: Settings, roles: [ROLES.SUPER_ADMIN] },
];

export default function AdminLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const visibleNav = allNavItems.filter((item) => item.roles.includes(user?.role));

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 bg-brand-950 text-white shrink-0">
        <div className="h-16 px-5 flex items-center gap-3 border-b border-white/10">
          <div className="h-9 w-9 rounded-lg bg-white/10 flex items-center justify-center">
            <UtensilsCrossed className="h-5 w-5 text-amber-400" />
          </div>
          <div>
            <p className="font-bold tracking-tight text-sm">NITER DINING</p>
            <p className="text-[11px] text-brand-300">Admin &amp; Operations</p>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {visibleNav.map(({ to, label, icon: Icon }) => {
            const active = location.pathname === to;
            return (
              <Link
                key={to}
                to={to}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  active
                    ? "bg-brand-800 text-white shadow-sm"
                    : "text-brand-200 hover:bg-white/5 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-white/10">
          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <p className="text-sm font-medium truncate">{user?.full_name}</p>
              <p className="text-xs text-amber-300/90 truncate">{user?.role_display}</p>
            </div>
            <button
              onClick={logout}
              className="p-2 rounded-lg text-brand-200 hover:bg-white/10 hover:text-white transition"
              title="Logout"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/60"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative z-50 w-64 max-w-[80vw] bg-brand-950 text-white flex flex-col">
            <div className="h-16 px-4 flex items-center justify-between border-b border-white/10">
              <span className="font-bold">NITER DINING</span>
              <button onClick={() => setSidebarOpen(false)}>
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="flex-1 overflow-y-auto p-3 space-y-1">
              {visibleNav.map(({ to, label, icon: Icon }) => (
                <Link
                  key={to}
                  to={to}
                  onClick={() => setSidebarOpen(false)}
                  className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-brand-100 hover:bg-white/10"
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </Link>
              ))}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between sticky top-0 z-20">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-base sm:text-lg font-semibold text-slate-800">
              NITER DINING Management Portal
            </h1>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden sm:inline-flex items-center rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-800 border border-brand-200">
              {user?.role_display}
            </span>
            <button
              onClick={logout}
              className="lg:hidden btn-secondary py-1.5 px-3 text-xs"
            >
              Logout
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
