import { useEffect, useState } from "react";
import { CalendarPlus, XCircle } from "lucide-react";
import { studentApi } from "../../api/studentApi";
import { useToast } from "../../context/ToastContext";
import { useConfirm } from "../../context/ConfirmContext";
import {
  EmptyState,
  LoadingSpinner,
  StatusBadge,
} from "../../components/common/UIPrimitives";
import {
  extractApiError,
  formatDate,
  formatDateTime,
  getTomorrowISO,
} from "../../utils/formatters";

export default function MealRequestPage() {
  const [mealTypes, setMealTypes] = useState([]);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [mealDate, setMealDate] = useState(getTomorrowISO());
  const [mealTypeId, setMealTypeId] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const toast = useToast();
  const confirm = useConfirm();

  const loadData = async () => {
    try {
      const [types, reqRes] = await Promise.all([
        studentApi.getMealTypes(),
        studentApi.getMealRequests(),
      ]);
      setMealTypes(types);
      if (types.length && !mealTypeId) setMealTypeId(String(types[0].id));
      setRequests(reqRes.results || reqRes);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRequest = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await studentApi.createMealRequest({
        meal_date: mealDate,
        meal_type: Number(mealTypeId),
      });
      toast.success("Meal request submitted successfully!");
      loadData();
    } catch (err) {
      toast.error(extractApiError(err, "Could not submit meal request."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancel = async (req) => {
    const ok = await confirm({
      title: "Cancel this meal request?",
      message: `${req.meal_type_name} on ${formatDate(req.meal_date)}. Any QR code issued for it will stop working.`,
      confirmLabel: "Cancel Request",
      danger: true,
    });
    if (!ok) return;
    try {
      await studentApi.cancelMealRequest(req.id);
      toast.info("Meal request cancelled.");
      loadData();
    } catch (err) {
      toast.error(extractApiError(err, "Cannot cancel this request."));
    }
  };

  if (loading) return <LoadingSpinner label="Loading meal requests..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Meal Request System</h1>
        <p className="text-sm text-slate-500 mt-1">
          Submit Lunch or Dinner requests ahead of time. Once approved, your one-time QR
          token will appear in the Active QR tab.
        </p>
      </div>

      {/* Request Form */}
      <form onSubmit={handleRequest} className="card p-6">
        <h2 className="text-base font-bold text-slate-900 mb-4">Request a Meal</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Meal Date
            </label>
            <input
              type="date"
              required
              value={mealDate}
              onChange={(e) => setMealDate(e.target.value)}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Meal Type
            </label>
            <select
              value={mealTypeId}
              onChange={(e) => setMealTypeId(e.target.value)}
              className="input-field"
              required
            >
              {mealTypes.map((mt) => (
                <option key={mt.id} value={mt.id}>
                  {mt.name} ({mt.service_start_time.slice(0, 5)} –{" "}
                  {mt.service_end_time.slice(0, 5)})
                </option>
              ))}
            </select>
          </div>
          <button type="submit" disabled={submitting} className="btn-primary">
            <CalendarPlus className="h-4 w-4" />
            {submitting ? "Submitting..." : "Submit Request"}
          </button>
        </div>
      </form>

      {/* Request List */}
      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200">
          <h2 className="text-base font-bold text-slate-900">My Meal Requests</h2>
        </div>
        {requests.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={CalendarPlus}
              title="No Meal Requests Yet"
              description="Use the form above to request your upcoming Lunch or Dinner."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-6 py-3">Date</th>
                  <th className="px-6 py-3">Meal Type</th>
                  <th className="px-6 py-3">Status</th>
                  <th className="px-6 py-3">QR Token</th>
                  <th className="px-6 py-3">Requested At</th>
                  <th className="px-6 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {requests.map((req) => (
                  <tr key={req.id} className="hover:bg-slate-50/70">
                    <td className="px-6 py-3.5 font-medium text-slate-900">
                      {formatDate(req.meal_date)}
                    </td>
                    <td className="px-6 py-3.5">{req.meal_type_name}</td>
                    <td className="px-6 py-3.5">
                      <StatusBadge status={req.status} />
                      {req.rejection_reason && (
                        <p className="text-xs text-rose-600 mt-1">
                          {req.rejection_reason}
                        </p>
                      )}
                    </td>
                    <td className="px-6 py-3.5">
                      {req.is_confirmed ? (
                        <StatusBadge status="SUCCESS" label="Meal Confirmed" />
                      ) : req.token_status ? (
                        <StatusBadge status={req.token_status} />
                      ) : (
                        <span className="text-xs text-slate-400">—</span>
                      )}
                    </td>
                    <td className="px-6 py-3.5 text-slate-500">
                      {formatDateTime(req.requested_at)}
                    </td>
                    <td className="px-6 py-3.5 text-right">
                      {!req.is_confirmed &&
                        (req.status === "PENDING" || req.status === "APPROVED") && (
                          <button
                            onClick={() => handleCancel(req)}
                            className="inline-flex items-center gap-1 text-xs font-semibold text-rose-600 hover:text-rose-800"
                          >
                            <XCircle className="h-3.5 w-3.5" />
                            Cancel
                          </button>
                        )}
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
