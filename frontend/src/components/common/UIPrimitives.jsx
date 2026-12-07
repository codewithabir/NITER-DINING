import { X } from "lucide-react";

export function StatCard({ title, value, subtitle, icon: Icon, accent = "brand" }) {
  const colors = {
    brand: "bg-brand-50 text-brand-800 border-brand-100",
    emerald: "bg-emerald-50 text-emerald-700 border-emerald-100",
    amber: "bg-amber-50 text-amber-700 border-amber-100",
    rose: "bg-rose-50 text-rose-700 border-rose-100",
    indigo: "bg-indigo-50 text-indigo-700 border-indigo-100",
  };
  return (
    <div className="card p-5 flex items-start justify-between gap-4">
      <div className="min-w-0">
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          {title}
        </p>
        <p className="mt-2 text-2xl font-bold text-slate-900 truncate">{value}</p>
        {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
      </div>
      {Icon && (
        <div
          className={`h-10 w-10 rounded-xl border flex items-center justify-center shrink-0 ${
            colors[accent] || colors.brand
          }`}
        >
          <Icon className="h-5 w-5" />
        </div>
      )}
    </div>
  );
}

const BADGE_STYLES = {
  APPROVED: "bg-emerald-50 text-emerald-700 border-emerald-200",
  SUCCESS: "bg-emerald-50 text-emerald-700 border-emerald-200",
  ACTIVE: "bg-emerald-50 text-emerald-700 border-emerald-200",
  CREDIT: "bg-emerald-50 text-emerald-700 border-emerald-200",
  QR_SCAN: "bg-brand-50 text-brand-800 border-brand-200",
  PENDING: "bg-amber-50 text-amber-700 border-amber-200",
  MANUAL_ENTRY: "bg-indigo-50 text-indigo-700 border-indigo-200",
  USED: "bg-slate-100 text-slate-700 border-slate-200",
  REJECTED: "bg-rose-50 text-rose-700 border-rose-200",
  CANCELLED: "bg-slate-100 text-slate-600 border-slate-200",
  EXPIRED: "bg-rose-50 text-rose-700 border-rose-200",
  REVOKED: "bg-rose-50 text-rose-700 border-rose-200",
  DEBIT: "bg-rose-50 text-rose-700 border-rose-200",
  ALREADY_USED: "bg-rose-50 text-rose-700 border-rose-200",
  INVALID_TOKEN: "bg-rose-50 text-rose-700 border-rose-200",
};

export function StatusBadge({ status, label }) {
  const style =
    BADGE_STYLES[status] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${style}`}
    >
      {label || status?.replace(/_/g, " ")}
    </span>
  );
}

export function LoadingSpinner({ label = "Loading..." }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 gap-3">
      <div className="h-8 w-8 animate-spin rounded-full border-4 border-brand-200 border-t-brand-900" />
      <p className="text-sm text-slate-500">{label}</p>
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="card p-10 text-center flex flex-col items-center">
      {Icon && (
        <div className="h-12 w-12 rounded-2xl bg-slate-100 text-slate-400 flex items-center justify-center mb-3">
          <Icon className="h-6 w-6" />
        </div>
      )}
      <h3 className="text-base font-semibold text-slate-800">{title}</h3>
      {description && (
        <p className="mt-1 text-sm text-slate-500 max-w-md">{description}</p>
      )}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function Modal({ open, onClose, title, children, maxWidth = "max-w-lg" }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs" onClick={onClose} />
      <div
        className={`relative z-10 w-full ${maxWidth} rounded-2xl bg-white shadow-xl border border-slate-200 max-h-[90vh] flex flex-col`}
      >
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200">
          <h3 className="text-lg font-bold text-slate-900">{title}</h3>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <div className="p-6 overflow-y-auto">{children}</div>
      </div>
    </div>
  );
}
