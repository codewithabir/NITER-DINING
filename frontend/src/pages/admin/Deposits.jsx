import React, { useEffect, useState } from "react";
import { api, money } from "../../lib/api";
import { useToast } from "../../components/Toast";

export default function Deposits() {
  const toast = useToast();
  const [list, setList] = useState({ results: [] });
  const [students, setStudents] = useState([]);
  const [form, setForm] = useState({ student_id: "", amount: "", method: "cash", deposit_date: "", note: "", reference: "" });
  const load = () => api.get("/admin/deposits/").then((r) => setList(r.data));
  useEffect(() => { load(); api.get("/admin/students/").then((r) => setStudents(r.data.results || r.data)); }, []);
  const save = async (e) => {
    e.preventDefault();
    try {
      await api.post("/admin/deposits/", { ...form, amount: Number(form.amount) });
      toast("Deposit recorded", "success");
      setForm({ student_id: "", amount: "", method: "cash", deposit_date: "", note: "", reference: "" });
      load();
    } catch (err) { toast(err.response?.data?.detail || "Failed", "error"); }
  };
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-display font-bold">Deposits</h2>
      <form onSubmit={save} className="card p-5 grid sm:grid-cols-3 gap-3">
        <div>
          <label className="label">Student</label>
          <select className="input" value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })} required>
            <option value="">Select</option>
            {students.map((s) => <option key={s.id} value={s.student_id}>{s.student_id} · {s.full_name}</option>)}
          </select>
        </div>
        <div><label className="label">Amount</label><input type="number" className="input" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} required /></div>
        <div><label className="label">Method</label>
          <select className="input" value={form.method} onChange={(e) => setForm({ ...form, method: e.target.value })}>
            <option value="cash">Cash</option><option value="bank_transfer">Bank Transfer</option><option value="mfs">MFS</option><option value="other">Other</option>
          </select>
        </div>
        <div><label className="label">Date</label><input type="date" className="input" value={form.deposit_date} onChange={(e) => setForm({ ...form, deposit_date: e.target.value })} required /></div>
        <div><label className="label">Reference</label><input className="input" value={form.reference} onChange={(e) => setForm({ ...form, reference: e.target.value })} /></div>
        <div><label className="label">Note</label><input className="input" value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} /></div>
        <div className="sm:col-span-3"><button className="btn-primary">Record deposit</button></div>
      </form>
      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600"><tr><th className="p-3 text-left">Date</th><th className="p-3 text-left">Student</th><th className="p-3 text-left">Amount</th><th className="p-3 text-left">Method</th><th className="p-3 text-left">Reference</th></tr></thead>
          <tbody>
            {(list.results || []).map((d) => (
              <tr key={d.id} className="border-t border-ink-100">
                <td className="p-3">{d.deposit_date}</td><td className="p-3">{d.student_id} · {d.student_name}</td>
                <td className="p-3 font-semibold">{money(d.amount)}</td><td className="p-3">{d.method_display}</td><td className="p-3 text-ink-500">{d.reference}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
