import { useEffect, useState } from "react";
import { History } from "lucide-react";
import { studentApi } from "../../api/studentApi";
import {
  EmptyState,
  LoadingSpinner,
  StatusBadge,
} from "../../components/common/UIPrimitives";
import { formatDate, formatDateTime } from "../../utils/formatters";

export default function MealHistoryPage() {
  const now = new Date();
  const [year, setYear] = useState(String(now.getFullYear()));
  const [month, setMonth] = useState(String(now.getMonth() + 1));
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadHistory = async () => {
    setLoading(true);
    try {
      const params = {};
      if (year) params.year = year;
      if (month) params.month = month;
      const res = await studentApi.getMealHistory(params);
      setRecords(res.results || res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [year, month]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Confirmed Meal History</h1>
          <p className="text-sm text-slate-500 mt-1">
            Only verified and confirmed meals appear here and count toward monthly charges.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            className="input-field w-36"
          >
            <option value="">All Months</option>
            {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
              <option key={m} value={m}>
                {new Date(2025, m - 1, 1).toLocaleString("en-US", { month: "long" })}
              </option>
            ))}
          </select>
          <input
            type="number"
            value={year}
            onChange={(e) => setYear(e.target.value)}
            className="input-field w-24"
            min="2020"
            max="2100"
          />
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading meal history..." />
      ) : records.length === 0 ? (
        <EmptyState
          icon={History}
          title="No Confirmed Meals Found"
          description="No verified meals recorded for the selected period."
        />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-6 py-3">Meal Date</th>
                  <th className="px-6 py-3">Meal Type</th>
                  <th className="px-6 py-3">Verification Method</th>
                  <th className="px-6 py-3">Verified Time</th>
                  <th className="px-6 py-3">Verified By</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {records.map((rec) => (
                  <tr key={rec.id} className="hover:bg-slate-50/70">
                    <td className="px-6 py-3.5 font-medium text-slate-900">
                      {formatDate(rec.meal_date)}
                    </td>
                    <td className="px-6 py-3.5">{rec.meal_type_name}</td>
                    <td className="px-6 py-3.5">
                      <StatusBadge
                        status={rec.verification_method}
                        label={
                          rec.verification_method === "QR_SCAN"
                            ? "QR Scan"
                            : "Admin Entry"
                        }
                      />
                    </td>
                    <td className="px-6 py-3.5 text-slate-600">
                      {formatDateTime(rec.verified_at)}
                    </td>
                    <td className="px-6 py-3.5 text-slate-500">
                      {rec.verified_by_name}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
