import { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { adminApi } from "../../api/adminApi";
import { useToast } from "../../context/ToastContext";
import { LoadingSpinner, Modal, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/formatters";

export default function BatchesPage() {
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    name: "",
    code: "",
    department: "",
    intake_year: new Date().getFullYear(),
  });
  const toast = useToast();

  const load = () => {
    setLoading(true);
    adminApi
      .getBatches()
      .then((res) => setBatches(res.results || res))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await adminApi.createBatch({ ...form, intake_year: Number(form.intake_year) });
      toast.success("Batch created successfully!");
      setOpen(false);
      setForm({ name: "", code: "", department: "", intake_year: new Date().getFullYear() });
      load();
    } catch (err) {
      toast.error(extractApiError(err, "Failed to create batch."));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Batch Management</h1>
          <p className="text-sm text-slate-500">
            Organize NITER students by academic batch and intake year.
          </p>
        </div>
        <button onClick={() => setOpen(true)} className="btn-primary">
          <Plus className="h-4 w-4" />
          New Batch
        </button>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {batches.map((b) => (
            <div key={b.id} className="card p-5 space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <span className="text-xs font-mono font-semibold text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
                    {b.code}
                  </span>
                  <h3 className="mt-1.5 text-base font-bold text-slate-900">{b.name}</h3>
                  <p className="text-xs text-slate-500">
                    {b.department || "General"} &middot; Intake {b.intake_year}
                  </p>
                </div>
                <StatusBadge
                  status={b.is_active ? "ACTIVE" : "CANCELLED"}
                  label={b.is_active ? "Active" : "Archived"}
                />
              </div>
              <div className="pt-3 border-t border-slate-100 flex justify-between text-xs text-slate-600">
                <span>Total Students: {b.student_count ?? 0}</span>
                <span className="text-emerald-700 font-semibold">
                  Dining Active: {b.active_student_count ?? 0}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Create Batch">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Batch Name *
            </label>
            <input
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="e.g. 13th Batch — Textile Engineering"
              className="input-field"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Code *
              </label>
              <input
                required
                value={form.code}
                onChange={(e) => setForm({ ...form, code: e.target.value })}
                placeholder="e.g. TE-13"
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Intake Year *
              </label>
              <input
                type="number"
                required
                value={form.intake_year}
                onChange={(e) => setForm({ ...form, intake_year: e.target.value })}
                className="input-field"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Department
            </label>
            <input
              value={form.department}
              onChange={(e) => setForm({ ...form, department: e.target.value })}
              placeholder="e.g. Textile Engineering / CSE / EEE"
              className="input-field"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Create Batch
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
