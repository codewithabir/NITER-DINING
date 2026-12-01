import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useToast } from "../../components/Toast";

export default function Batches() {
  const toast = useToast();
  const [list, setList] = useState([]);
  const [form, setForm] = useState({ name: "", year: new Date().getFullYear(), is_active: true });
  const load = () => api.get("/admin/batches/").then((r) => setList(r.data.results || r.data));
  useEffect(() => { load(); }, []);
  const save = async (e) => {
    e.preventDefault();
    try { await api.post("/admin/batches/", form); toast("Batch created", "success"); setForm({ name: "", year: new Date().getFullYear(), is_active: true }); load(); }
    catch (err) { toast(err.response?.data?.detail || "Failed", "error"); }
  };
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-display font-bold">Batches</h2>
      <form onSubmit={save} className="card p-5 grid sm:grid-cols-3 gap-3 items-end">
        <div><label className="label">Name</label><input className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></div>
        <div><label className="label">Year</label><input type="number" className="input" value={form.year} onChange={(e) => setForm({ ...form, year: Number(e.target.value) })} required /></div>
        <button className="btn-primary">Create batch</button>
      </form>
      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600"><tr><th className="p-3 text-left">Name</th><th className="p-3 text-left">Year</th><th className="p-3 text-left">Active students</th></tr></thead>
          <tbody>
            {list.map((b) => (
              <tr key={b.id} className="border-t border-ink-100">
                <td className="p-3 font-semibold">{b.name}</td><td className="p-3">{b.year}</td><td className="p-3">{b.student_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
