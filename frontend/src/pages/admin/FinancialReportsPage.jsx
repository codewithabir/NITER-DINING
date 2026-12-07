import { useEffect, useState } from "react";
import { Lock, Calculator, TrendingUp, Receipt, Wallet } from "lucide-react";
import { adminApi } from "../../api/adminApi";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { useConfirm } from "../../context/ConfirmContext";
import {
  LoadingSpinner,
  StatCard,
  StatusBadge,
} from "../../components/common/UIPrimitives";
import { ROLES } from "../../utils/constants";
import { extractApiError, formatBDT } from "../../utils/formatters";

export default function FinancialReportsPage() {
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [finalizing, setFinalizing] = useState(false);
  const { user } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();

  const canFinalize = [ROLES.SUPER_ADMIN, ROLES.ACCOUNTANT].includes(user?.role);

  const load = async () => {
    setLoading(true);
    try {
      const res = await adminApi.getFinancialReports({ year, month });
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [year, month]);

  const handleFinalize = async () => {
    const ok = await confirm({
      title: `Finalize ${year}-${String(month).padStart(2, "0")}?`,
      message:
        "This locks the monthly meal rate as a permanent snapshot and debits every student's ledger for their confirmed meals. It cannot be undone — later corrections must be made as adjustments.",
      confirmLabel: "Finalize Month",
      danger: true,
    });
    if (!ok) return;
    setFinalizing(true);
    try {
      await adminApi.finalizeMonth(year, month);
      toast.success("Monthly financial summary finalized & student ledgers debited!");
      load();
    } catch (err) {
      toast.error(extractApiError(err, "Finalization failed."));
    } finally {
      setFinalizing(false);
    }
  };

  if (loading) return <LoadingSpinner label="Calculating monthly financials..." />;
  if (!data) return null;

  const p = data.selected_period;
  const surplus = Number(p.surplus_or_deficit || 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Monthly Financial Reports
          </h1>
          <p className="text-sm text-slate-500">
            Meal Rate = Total Monthly Expense &divide; Total Confirmed Meals. Deposits are
            prepaid liabilities, not revenue.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={month}
            onChange={(e) => setMonth(Number(e.target.value))}
            className="input-field w-36"
          >
            {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
              <option key={m} value={m}>
                {new Date(2025, m - 1, 1).toLocaleString("en-US", { month: "long" })}
              </option>
            ))}
          </select>
          <input
            type="number"
            value={year}
            onChange={(e) => setYear(Number(e.target.value))}
            className="input-field w-24"
          />
          {canFinalize && !p.is_finalized && (
            <button
              onClick={handleFinalize}
              disabled={finalizing}
              className="btn-primary"
            >
              <Lock className="h-4 w-4" />
              {finalizing ? "Finalizing..." : "Finalize Month"}
            </button>
          )}
        </div>
      </div>

      {/* Period Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Meal Rate (Cost / Meal)"
          value={formatBDT(p.meal_rate)}
          subtitle={`${p.total_confirmed_meals} meals (${p.total_lunch_meals}L / ${p.total_dinner_meals}D)`}
          icon={Calculator}
          accent="brand"
        />
        <StatCard
          title="Total Dining Expenses"
          value={formatBDT(p.total_expense)}
          subtitle={`Bazar: ${formatBDT(p.total_bazar_expense)} · Other: ${formatBDT(
            p.total_other_expense
          )}`}
          icon={Receipt}
          accent="amber"
        />
        <StatCard
          title="Allocated Meal Charges"
          value={formatBDT(p.total_allocated_charges)}
          subtitle={`Status: ${p.is_finalized ? "FINALIZED" : "LIVE RUNNING"}`}
          icon={Wallet}
          accent="indigo"
        />
        <StatCard
          title="Dining Surplus / Deficit"
          value={formatBDT(surplus)}
          subtitle={`Prepaid Deposits: ${formatBDT(p.total_deposits)}`}
          icon={TrendingUp}
          accent={surplus >= 0 ? "emerald" : "rose"}
        />
      </div>

      {/* Historical Finalized Snapshots */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-base font-bold text-slate-900">
            Historical Monthly Snapshots
          </h2>
          <StatusBadge
            status={p.is_finalized ? "APPROVED" : "PENDING"}
            label={p.is_finalized ? "Selected Month Finalized" : "Selected Month Open"}
          />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-5 py-3">Period</th>
                <th className="px-5 py-3">Meals (L/D)</th>
                <th className="px-5 py-3">Total Expense</th>
                <th className="px-5 py-3">Meal Rate</th>
                <th className="px-5 py-3">Allocated</th>
                <th className="px-5 py-3">Surplus/Deficit</th>
                <th className="px-5 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {data.historical_summaries.map((h) => (
                <tr key={h.id}>
                  <td className="px-5 py-3.5 font-semibold">
                    {h.year}-{String(h.month).padStart(2, "0")}
                  </td>
                  <td className="px-5 py-3.5">
                    {h.total_confirmed_meals} ({h.total_lunch_meals}L / {h.total_dinner_meals}D)
                  </td>
                  <td className="px-5 py-3.5">{formatBDT(h.total_expense)}</td>
                  <td className="px-5 py-3.5 font-semibold text-brand-900">
                    {formatBDT(h.meal_rate)}
                  </td>
                  <td className="px-5 py-3.5">{formatBDT(h.total_allocated_charges)}</td>
                  <td className="px-5 py-3.5 font-semibold">
                    {formatBDT(h.surplus_or_deficit)}
                  </td>
                  <td className="px-5 py-3.5">
                    <StatusBadge
                      status={h.is_finalized ? "APPROVED" : "PENDING"}
                      label={h.is_finalized ? "Finalized" : "Draft"}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
