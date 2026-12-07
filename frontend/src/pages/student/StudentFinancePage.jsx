import { useEffect, useState } from "react";
import { Wallet, ArrowDownCircle, Receipt, Calculator } from "lucide-react";
import { studentApi } from "../../api/studentApi";
import {
  EmptyState,
  LoadingSpinner,
  StatCard,
  StatusBadge,
} from "../../components/common/UIPrimitives";
import { formatBDT, formatDateTime } from "../../utils/formatters";

export default function StudentFinancePage() {
  const [summary, setSummary] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([studentApi.getBalance(), studentApi.getTransactions()])
      .then(([bal, tx]) => {
        setSummary(bal);
        setTransactions(tx.results || tx);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading your financial ledger..." />;
  if (!summary) return null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Student Financial Dashboard</h1>
        <p className="text-sm text-slate-500 mt-1">
          Your personal transaction ledger (Balance = Total Credits &minus; Total Debits).
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Current Balance"
          value={formatBDT(summary.current_balance)}
          subtitle="Available prepaid balance"
          icon={Wallet}
          accent={Number(summary.current_balance) >= 0 ? "emerald" : "rose"}
        />
        <StatCard
          title="Total Deposits"
          value={formatBDT(summary.total_deposits)}
          subtitle="Prepaid credits"
          icon={ArrowDownCircle}
          accent="indigo"
        />
        <StatCard
          title="Total Meal Charges"
          value={formatBDT(summary.total_meal_charges)}
          subtitle={`Adjustments: ${formatBDT(summary.other_adjustments)}`}
          icon={Receipt}
          accent="amber"
        />
        <StatCard
          title="Current Meal Rate"
          value={formatBDT(summary.current_month_meal_rate)}
          subtitle={`${summary.current_month_confirmed_meals} confirmed meals this month`}
          icon={Calculator}
          accent="brand"
        />
      </div>

      {/* Monthly Finalized History */}
      {summary.monthly_history?.length > 0 && (
        <div className="card overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-200">
            <h2 className="text-base font-bold text-slate-900">
              Finalized Monthly Statements
            </h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-6 py-3">Month</th>
                  <th className="px-6 py-3">Confirmed Meals</th>
                  <th className="px-6 py-3">Meal Rate</th>
                  <th className="px-6 py-3 text-right">Total Meal Charge</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {summary.monthly_history.map((m) => (
                  <tr key={`${m.year}-${m.month}`}>
                    <td className="px-6 py-3.5 font-semibold text-slate-900">
                      {m.year}-{String(m.month).padStart(2, "0")}
                    </td>
                    <td className="px-6 py-3.5">{m.confirmed_meals}</td>
                    <td className="px-6 py-3.5">{formatBDT(m.meal_rate)}</td>
                    <td className="px-6 py-3.5 text-right font-semibold text-rose-700">
                      {formatBDT(m.meal_charge)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Transaction Ledger */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200">
          <h2 className="text-base font-bold text-slate-900">
            Deposit &amp; Transaction Ledger
          </h2>
        </div>
        {transactions.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={Wallet}
              title="No Transactions Yet"
              description="Your deposits and finalized monthly meal charges will appear here."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-6 py-3">Date &amp; Time</th>
                  <th className="px-6 py-3">Type</th>
                  <th className="px-6 py-3">Category</th>
                  <th className="px-6 py-3">Description</th>
                  <th className="px-6 py-3 text-right">Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {transactions.map((tx) => (
                  <tr key={tx.id} className="hover:bg-slate-50/70">
                    <td className="px-6 py-3.5 text-slate-500">
                      {formatDateTime(tx.created_at)}
                    </td>
                    <td className="px-6 py-3.5">
                      <StatusBadge status={tx.entry_type} />
                    </td>
                    <td className="px-6 py-3.5 text-slate-700">
                      {tx.category.replace(/_/g, " ")}
                    </td>
                    <td className="px-6 py-3.5 text-slate-800">{tx.description}</td>
                    <td
                      className={`px-6 py-3.5 text-right font-bold ${
                        tx.entry_type === "CREDIT"
                          ? "text-emerald-700"
                          : "text-rose-700"
                      }`}
                    >
                      {tx.entry_type === "CREDIT" ? "+" : "-"}
                      {formatBDT(tx.amount)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
