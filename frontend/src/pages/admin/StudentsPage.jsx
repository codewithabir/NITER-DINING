import { useEffect, useState } from "react";
import { UserPlus, Search, Power, Eye } from "lucide-react";
import { adminApi } from "../../api/adminApi";
import { useToast } from "../../context/ToastContext";
import { useConfirm } from "../../context/ConfirmContext";
import {
  LoadingSpinner,
  Modal,
  StatusBadge,
} from "../../components/common/UIPrimitives";
import { extractApiError, formatBDT, formatDate } from "../../utils/formatters";

const EMPTY_FORM = {
  student_id: "",
  full_name: "",
  email: "",
  phone: "",
  password: "",
  batch: "",
  room_number: "",
  hall_name: "NITER Main Hall",
  guardian_phone: "",
};

export default function StudentsPage() {
  const [students, setStudents] = useState([]);
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [batchFilter, setBatchFilter] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [historyData, setHistoryData] = useState(null);
  const toast = useToast();
  const confirm = useConfirm();

  const loadData = async () => {
    setLoading(true);
    try {
      const params = {};
      if (search) params.search = search;
      if (batchFilter) params.batch = batchFilter;
      const [sRes, bRes] = await Promise.all([
        adminApi.getStudents(params),
        adminApi.getBatches(),
      ]);
      setStudents(sRes.results || sRes);
      setBatches(bRes.results || bRes);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [batchFilter]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    loadData();
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await adminApi.createStudent({ ...form, batch: Number(form.batch) });
      toast.success("Student account created successfully!");
      setModalOpen(false);
      setForm(EMPTY_FORM);
      loadData();
    } catch (err) {
      toast.error(extractApiError(err, "Failed to create student."));
    } finally {
      setSaving(false);
    }
  };

  const handleToggle = async (student) => {
    const deactivating = student.dining_active;
    const ok = await confirm({
      title: `${deactivating ? "Deactivate" : "Activate"} dining access?`,
      message: deactivating
        ? `${student.full_name} (${student.student_id}) will be blocked from new meal requests and QR verification. Their history and balance are kept.`
        : `${student.full_name} (${student.student_id}) will be able to request meals again.`,
      confirmLabel: deactivating ? "Deactivate" : "Activate",
      danger: deactivating,
    });
    if (!ok) return;
    try {
      await adminApi.toggleStudentDining(student.id);
      toast.info(
        `Dining access ${student.dining_active ? "deactivated" : "activated"} for ${
          student.student_id
        }.`
      );
      loadData();
    } catch (err) {
      toast.error(extractApiError(err, "Failed to update dining status."));
    }
  };

  const openHistory = async (id) => {
    try {
      const data = await adminApi.getStudentHistory(id);
      setHistoryData(data);
    } catch (err) {
      toast.error(extractApiError(err, "Failed to load student history."));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Student Management</h1>
          <p className="text-sm text-slate-500">
            Register students, manage dining access, and inspect individual ledgers.
          </p>
        </div>
        <button
          onClick={() => {
            setForm({
              ...EMPTY_FORM,
              batch: batches[0] ? String(batches[0].id) : "",
            });
            setModalOpen(true);
          }}
          className="btn-primary"
        >
          <UserPlus className="h-4 w-4" />
          Add Student
        </button>
      </div>

      {/* Filters */}
      <form
        onSubmit={handleSearchSubmit}
        className="card p-4 flex flex-col sm:flex-row gap-3"
      >
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Student ID, name, or room..."
            className="input-field pl-10"
          />
        </div>
        <select
          value={batchFilter}
          onChange={(e) => setBatchFilter(e.target.value)}
          className="input-field sm:w-56"
        >
          <option value="">All Batches</option>
          {batches.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name} ({b.code})
            </option>
          ))}
        </select>
        <button type="submit" className="btn-secondary">
          Search
        </button>
      </form>

      {/* Table */}
      {loading ? (
        <LoadingSpinner label="Loading students..." />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3">Student ID</th>
                  <th className="px-5 py-3">Name &amp; Email</th>
                  <th className="px-5 py-3">Batch</th>
                  <th className="px-5 py-3">Hall / Room</th>
                  <th className="px-5 py-3">Balance</th>
                  <th className="px-5 py-3">Dining Access</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {students.map((s) => (
                  <tr key={s.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3.5 font-mono font-semibold text-brand-900">
                      {s.student_id}
                    </td>
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-slate-900">{s.full_name}</p>
                      <p className="text-xs text-slate-500">{s.email}</p>
                    </td>
                    <td className="px-5 py-3.5">{s.batch_name}</td>
                    <td className="px-5 py-3.5 text-slate-600">
                      {s.hall_name} {s.room_number ? `· ${s.room_number}` : ""}
                    </td>
                    <td
                      className={`px-5 py-3.5 font-semibold ${
                        Number(s.balance) >= 0 ? "text-emerald-700" : "text-rose-700"
                      }`}
                    >
                      {formatBDT(s.balance)}
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge
                        status={s.dining_active ? "ACTIVE" : "REVOKED"}
                        label={s.dining_active ? "Active" : "Inactive"}
                      />
                    </td>
                    <td className="px-5 py-3.5 text-right space-x-2">
                      <button
                        onClick={() => openHistory(s.id)}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-brand-800 hover:underline"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        History
                      </button>
                      <button
                        onClick={() => handleToggle(s)}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-slate-900"
                      >
                        <Power className="h-3.5 w-3.5" />
                        {s.dining_active ? "Deactivate" : "Activate"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Create Student Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Register New Student"
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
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
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Batch *
              </label>
              <select
                required
                value={form.batch}
                onChange={(e) => setForm({ ...form, batch: e.target.value })}
                className="input-field"
              >
                <option value="">Select Batch</option>
                {batches.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Full Name *
              </label>
              <input
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Email *
              </label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Initial Password *
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Room Number
              </label>
              <input
                value={form.room_number}
                onChange={(e) => setForm({ ...form, room_number: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Phone
              </label>
              <input
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="input-field"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? "Creating..." : "Create Student"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Student History Modal */}
      <Modal
        open={Boolean(historyData)}
        onClose={() => setHistoryData(null)}
        title={
          historyData
            ? `${historyData.student.full_name} (${historyData.student.student_id})`
            : ""
        }
        maxWidth="max-w-2xl"
      >
        {historyData && (
          <div className="space-y-5">
            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                <p className="text-xs text-slate-500">Deposits</p>
                <p className="font-bold text-slate-900">
                  {formatBDT(historyData.financial_summary.total_deposits)}
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                <p className="text-xs text-slate-500">Meal Charges</p>
                <p className="font-bold text-rose-700">
                  {formatBDT(historyData.financial_summary.total_meal_charges)}
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                <p className="text-xs text-slate-500">Balance</p>
                <p className="font-bold text-emerald-700">
                  {formatBDT(historyData.financial_summary.current_balance)}
                </p>
              </div>
            </div>
            <div>
              <h4 className="text-sm font-bold text-slate-800 mb-2">
                Recent Confirmed Meals
              </h4>
              {historyData.recent_meals.length === 0 ? (
                <p className="text-xs text-slate-500">No confirmed meals yet.</p>
              ) : (
                <div className="max-h-64 overflow-y-auto divide-y divide-slate-200 border border-slate-200 rounded-xl">
                  {historyData.recent_meals.map((m) => (
                    <div
                      key={m.id}
                      className="px-4 py-2.5 flex items-center justify-between text-xs"
                    >
                      <span>
                        <strong>{formatDate(m.meal_date)}</strong> &middot; {m.meal_type}
                      </span>
                      <StatusBadge status={m.verification_method} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
