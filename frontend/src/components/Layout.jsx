import React, { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { useToast } from "./Toast";
import { LayoutDashboard, Users, CalendarDays, ClipboardList, QrCode, Wallet, UtensilsCrossed, Receipt, BarChart3, LogOut, Menu as MenuIcon, X, ShieldCheck } from "lucide-react";

const studentNav = [
  { to: "/student", label: "Dashboard", icon: LayoutDashboard },
  { to: "/student/menu", label: "Menus", icon: UtensilsCrossed },
  { to: "/student/requests", label: "Meal Requests", icon: ClipboardList },
  { to: "/student/qr", label: "My QR", icon: QrCode },
  { to: "/student/history", label: "Meal History", icon: CalendarDays },
  { to: "/student/wallet", label: "Wallet", icon: Wallet },
];
const adminNav = [
  { to: "/admin", label: "Dashboard", icon: LayoutDashboard },
  { to: "/admin/students", label: "Students", icon: Users },
  { to: "/admin/batches", label: "Batches", icon: Users },
  { to: "/admin/menus", label: "Menus", icon: UtensilsCrossed },
  { to: "/admin/requests", label: "Meal Requests", icon: ClipboardList },
  { to: "/admin/scanner", label: "QR Scanner", icon: QrCode },
  { to: "/admin/manual", label: "Manual Entry", icon: ShieldCheck },
  { to: "/admin/deposits", label: "Deposits", icon: Wallet },
  { to: "/admin/expenses", label: "Expenses", icon: Receipt },
  { to: "/admin/reports", label: "Reports", icon: BarChart3 },
  { to: "/admin/audit", label: "Audit Logs", icon: ShieldCheck },
];

export default function Layout({ variant = "admin" }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const nav = variant === "student" ? studentNav : adminNav;

  const handleLogout = async () => {
    await logout();
    toast("Signed out", "success");
    navigate(variant === "admin" ? "/admin" : "/login");
  };

  const SidebarContent = (
    <div className="flex flex-col h-full">
      <div className="px-6 py-5 border-b border-white/10">
        <Link to="/" className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-accent-500 flex items-center justify-center font-display font-extrabold text-brand-900">N</div>
          <div>
            <div className="font-display font-bold text-white leading-tight">NITER DINING</div>
            <div className="text-xs text-brand-200">Smart Dining System</div>
          </div>
        </Link>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {nav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/student" || item.to === "/admin"}
            onClick={() => setOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition ${
                isActive ? "bg-white/15 text-white" : "text-brand-100 hover:bg-white/8 hover:text-white"
              }`
            }
          >
            <item.icon size={18} />
            {item.label}
          </NavLink>
        ))}
      </nav>
      <div className="px-4 py-4 border-t border-white/10">
        <div className="text-xs text-brand-200 mb-2">{user?.full_name}</div>
        <div className="text-xs text-brand-300 mb-3">{user?.role?.replace("_", " ")}</div>
        <button onClick={handleLogout} className="w-full flex items-center gap-2 px-3 py-2 rounded-xl text-sm text-brand-100 hover:bg-white/8 hover:text-white transition">
          <LogOut size={16} /> Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex">
      <aside className="hidden lg:block w-64 bg-brand-800 text-white shrink-0">{SidebarContent}</aside>
      {open && (
        <div className="lg:hidden fixed inset-0 z-40">
          <div className="absolute inset-0 bg-black/40" onClick={() => setOpen(false)} />
          <aside className="absolute left-0 top-0 bottom-0 w-64 bg-brand-800 text-white">{SidebarContent}</aside>
        </div>
      )}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-ink-100 px-4 lg:px-8 py-4 flex items-center justify-between">
          <button className="lg:hidden p-2 rounded-lg hover:bg-ink-100" onClick={() => setOpen(true)}>
            <MenuIcon size={20} />
          </button>
          <div className="font-display font-semibold text-ink-800">
            {variant === "student" ? "Student Portal" : "Administration"}
          </div>
          <div className="text-sm text-ink-500 hidden sm:block">{new Date().toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" })}</div>
        </header>
        <main className="flex-1 p-4 lg:p-8 overflow-x-hidden">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
