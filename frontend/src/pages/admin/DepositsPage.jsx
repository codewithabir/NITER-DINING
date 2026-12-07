import { useEffect, useState } from "react";
import { Plus, Search } from "lucide-react";
import { adminApi } from "../../api/adminApi";
import { useToast } from "../../context/ToastContext";
import { LoadingSpinner, Modal } from "../../components/common/UIPrimitives";
import {
  extractApiError,
  formatBDT,
  formatDate,
  getTodayISO,
} from "../../utils/formatters";

export default function DepositsPage() {
  const [deposits, setDeposits] = useState([]);
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    student: "",
    amount: "",
    payment_method: "CASH",
    reference_no: "",
    deposit_date: getTodayISO(),
    notes: "",
  });
  const toast = useToast();

  const load = async () => {
    setLoading(true);
    try {
      const [dRes, sRes] = await Promise.all([
        adminApi.getDeposits(search ? { search } : {}),
        adminApi.getStudents({ page_size: 100 }),
      ]);
      setDeposits(dRes.results || dRes);
      setStudents(sRes.results || sRes);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await adminApi.createDeposit({
        ...form,
        student: Number(form.student),
      });
      toast.success("Deposit recorded and credited to student ledger!");
      setOpen(false);
      setForm({
        student: "",
        amount: "",
        payment_method: "CASH",
        reference_no: "",
        deposit_date: getTodayISO(),
        notes: "",
      });
      load();
    } catch (err) {
      toast.error(extractApiError(err, "Failed to record deposit."));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Student Deposits</h1>
          <p className="text-sm text-slate-500">
            Deposits are prepaid student balances credited directly to their ledger.
          </p>
        </div>
        <button onClick={() => setOpen(true)} className="btn-primary">
          <Plus className="h-4 w-4" />
          Record Deposit
        </button>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          load();
        }}
        className="card p-4 flex gap-3"
      >
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Student ID, name, or transaction reference..."
            className="input-field pl-10"
          />
        </div>
        <button type="submit" className="btn-secondary">
          Search
        </button>
      </form>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3">Date</th>
                  <th className="px-5 py-3">Student</th>
                  <th className="px-5 py-3">Method</th>
                  <th className="px-5 py-3">Reference</th>
                  <th className="px-5 py-3">Recorded By</th>
                  <th className="px-5 py-3 text-right">Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {deposits.map((d) => (
                  <tr key={d.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3.5">{formatDate(d.deposit_date)}</td>
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-slate-900">{d.student_name}</p>
                      <p className="text-xs text-slate-500">{d.student_code}</p>
                    </td>
                    <td className="px-5 py-3.5">{d.payment_method_display}</td>
                    <td className="px-5 py-3.5 font-mono text-xs text-slate-600">
                      {d.reference_no || "—"}
                    </td>
                    <td className="px-5 py-3.5 text-slate-500">{d.recorded_by_name}</td>
                    <td className="px-5 py-3.5 text-right font-bold text-emerald-700">
                      {formatBDT(d.amount)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Record Student Deposit">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Student *
            </label>
            <select
              required
              value={form.student}
              onChange={(e) => setForm({ ...form, student: e.target.value })}
              className="input-field"
            >
              <option value="">Select Student</option>
              {students.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.student_id} — {s.full_name}
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Amount (BDT ৳) *
              </label>
              <input
                type="number"
                step="0.01"
                min="1"
                required
                value={form.amount}
                onChange={(e) => setForm({ ...form, amount: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Deposit Date *
              </label>
              <input
                type="date"
                required
                value={form.deposit_date}
                onChange={(e) => setForm({ ...form, deposit_date: e.target.value })}
                className="input-field"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Payment Method *
              </label>
              <select
                value={form.payment_method}
                onChange={(e) => setForm({ ...form, payment_method: e.target.value })}
                className="input-field"
              >
                <option value="CASH">Cash</option>
                <option value="BANK_TRANSFER">Bank Transfer</option>
                <option value="MFS">Mobile Financial Service (bKash/Nagad)</option>
                <option value="OTHER">Other</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Reference No.
              </label>
              <input
                value={form.reference_no}
                onChange={(e) => setForm({ ...form, reference_no: e.target.value })}
                placeholder="TrxID / Receipt #"
                className="input-field"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Notes
            </label>
            <input
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              className="input-field"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Record Deposit
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
