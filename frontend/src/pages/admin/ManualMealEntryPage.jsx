import { useEffect, useState } from "react";
import { Edit3 } from "lucide-react";
import { adminApi } from "../../api/adminApi";
import { managerApi } from "../../api/managerApi";
import { useToast } from "../../context/ToastContext";
import { extractApiError, getTodayISO } from "../../utils/formatters";

export default function ManualMealEntryPage() {
  const [mealTypes, setMealTypes] = useState([]);
  const [form, setForm] = useState({
    student_id: "",
    meal_date: getTodayISO(),
    meal_type: "",
    reason: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const toast = useToast();

  useEffect(() => {
    adminApi.getMealTypes().then((types) => {
      setMealTypes(types);
      if (types.length) setForm((f) => ({ ...f, meal_type: String(types[0].id) }));
    });
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const rec = await managerApi.manualMealEntry({
        ...form,
        meal_type: Number(form.meal_type),
      });
      toast.success(
        `Manual ${rec.meal_type_name} confirmed for ${rec.student_name} (${rec.student_code}).`
      );
      setForm((f) => ({ ...f, student_id: "", reason: "" }));
    } catch (err) {
      toast.error(extractApiError(err, "Could not record manual meal."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Manual Meal Entry</h1>
        <p className="text-sm text-slate-500 mt-1">
          Use only for authorized exceptions (e.g., phone battery dead). All manual
          entries record your identity and are permanently logged in the audit trail.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card p-6 space-y-4">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1.5">
            Student ID *
          </label>
          <input
            required
            value={form.student_id}
            onChange={(e) => setForm({ ...form, student_id: e.target.value })}
            placeholder="e.g. NITER-21-001"
            className="input-field"
          />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Meal Date *
            </label>
            <input
              type="date"
              required
              value={form.meal_date}
              onChange={(e) => setForm({ ...form, meal_date: e.target.value })}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              Meal Type *
            </label>
            <select
              required
              value={form.meal_type}
              onChange={(e) => setForm({ ...form, meal_type: e.target.value })}
              className="input-field"
            >
              {mealTypes.map((mt) => (
                <option key={mt.id} value={mt.id}>
                  {mt.name}
                </option>
              ))}
            </select>
          </div>
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1.5">
            Reason for Manual Entry *
          </label>
          <textarea
            required
            rows={3}
            value={form.reason}
            onChange={(e) => setForm({ ...form, reason: e.target.value })}
            placeholder="Explain why QR scan was not used..."
            className="input-field"
          />
        </div>
        <button type="submit" disabled={submitting} className="btn-primary">
          <Edit3 className="h-4 w-4" />
          {submitting ? "Recording..." : "Confirm Manual Meal"}
        </button>
      </form>
    </div>
  );
}
