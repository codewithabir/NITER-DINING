import { useEffect, useState } from "react";
import { Check, X, RefreshCw, ShieldOff } from "lucide-react";
import { managerApi } from "../../api/managerApi";
import { useToast } from "../../context/ToastContext";
import { useConfirm } from "../../context/ConfirmContext";
import { LoadingSpinner, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError, formatDate, formatDateTime } from "../../utils/formatters";

export default function MealRequestsPage() {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("PENDING");
  const [dateFilter, setDateFilter] = useState("");
  const toast = useToast();
  const confirm = useConfirm();

  const load = async () => {
    setLoading(true);
    try {
      const params = {};
      if (statusFilter) params.status = statusFilter;
      if (dateFilter) params.meal_date = dateFilter;
      const res = await managerApi.getMealRequests(params);
      setRequests(res.results || res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [statusFilter, dateFilter]);

  const act = async (fn, successMsg) => {
    try {
      await fn();
      toast.success(successMsg);
      load();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const who = (r) => `${r.student_name} (${r.student_code}) — ${r.meal_type_name}, ${formatDate(r.meal_date)}`;

  const handleApprove = async (r) => {
    const ok = await confirm({
      title: "Approve meal request?",
      message: `${who(r)}. A one-time QR token will be issued to the student.`,
      confirmLabel: "Approve & Issue QR",
    });
    if (ok) act(() => managerApi.approveRequest(r.id), "Request approved & QR token issued!");
  };

  const handleReject = async (r) => {
    const reason = await confirm({
      title: "Reject meal request?",
      message: who(r),
      confirmLabel: "Reject Request",
      danger: true,
      requireReason: true,
      reasonPlaceholder: "Reason shown to the student (required)",
    });
    if (reason) act(() => managerApi.rejectRequest(r.id, reason), "Request rejected.");
  };

  const handleReissue = async (r) => {
    const ok = await confirm({
      title: "Reissue QR token?",
      message: `${who(r)}. The current QR code will stop working immediately.`,
      confirmLabel: "Reissue Token",
    });
    if (ok) act(() => managerApi.reissueToken(r.id), "New QR token reissued!");
  };

  const handleRevoke = async (r) => {
    const ok = await confirm({
      title: "Revoke active QR token?",
      message: `${who(r)}. The student will not be able to use this QR until a new one is issued.`,
      confirmLabel: "Revoke Token",
      danger: true,
    });
    if (ok) act(() => managerApi.revokeToken(r.id), "Active QR token revoked.");
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Meal Request Management</h1>
          <p className="text-sm text-slate-500">
            Approve requests to generate secure one-time QR tokens, or manage active tokens.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input-field w-40"
          >
            <option value="">All Statuses</option>
            <option value="PENDING">Pending</option>
            <option value="APPROVED">Approved</option>
            <option value="REJECTED">Rejected</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
          <input
            type="date"
            value={dateFilter}
            onChange={(e) => setDateFilter(e.target.value)}
            className="input-field w-44"
          />
        </div>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3">Student</th>
                  <th className="px-5 py-3">Meal</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">QR Token</th>
                  <th className="px-5 py-3">Requested</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {requests.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-slate-900">{r.student_name}</p>
                      <p className="text-xs text-slate-500">
                        {r.student_code} &middot; {r.batch_name}
                      </p>
                    </td>
                    <td className="px-5 py-3.5">
                      <p className="font-medium">{r.meal_type_name}</p>
                      <p className="text-xs text-slate-500">{formatDate(r.meal_date)}</p>
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge status={r.status} />
                    </td>
                    <td className="px-5 py-3.5">
                      {r.is_confirmed ? (
                        <StatusBadge status="SUCCESS" label="Verified" />
                      ) : r.token_status ? (
                        <StatusBadge status={r.token_status} />
                      ) : (
                        <span className="text-xs text-slate-400">—</span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-500">
                      {formatDateTime(r.requested_at)}
                    </td>
                    <td className="px-5 py-3.5 text-right space-x-1.5">
                      {r.status === "PENDING" && (
                        <>
                          <button
                            onClick={() => handleApprove(r)}
                            className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                          >
                            <Check className="h-3.5 w-3.5" />
                            Approve
                          </button>
                          <button
                            onClick={() => handleReject(r)}
                            className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
                          >
                            <X className="h-3.5 w-3.5" />
                            Reject
                          </button>
                        </>
                      )}
                      {r.status === "APPROVED" && !r.is_confirmed && (
                        <>
                          <button
                            onClick={() => handleReissue(r)}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                            title="Reissue QR Token"
                          >
                            <RefreshCw className="h-3.5 w-3.5" />
                            Reissue
                          </button>
                          <button
                            onClick={() => handleRevoke(r)}
                            className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-2.5 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                            title="Revoke Active Token"
                          >
                            <ShieldOff className="h-3.5 w-3.5" />
                            Revoke
                          </button>
                        </>
                      )}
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
