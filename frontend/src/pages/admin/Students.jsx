import React, { useEffect, useState } from "react";
import { api, money } from "../../lib/api";
import { useToast } from "../../components/Toast";

export default function Students() {
  const toast = useToast();
  const [list, setList] = useState({ results: [] });
  const [batches, setBatches] = useState([]);
  const [search, setSearch] = useState("");
  const [batch, setBatch] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ student_id: "", full_name: "", batch: "", department: "Textile Engineering", session: "", password: "student12345", dining_active: true });

  const load = () => {
    const params = new URLSearchParams();
    if (search) params.set("search", search);
    if (batch) params.set("batch", batch);
    api.get(`/admin/students/?${params}`).then((r) => setList(r.data));
  };
  useEffect(() => { load(); api.get("/admin/batches/").then((r) => setBatches(r.data.results || r.data)); }, []);

  const save = async (e) => {
    e.preventDefault();
    try {
      await api.post("/admin/students/", { ...form, batch: Number(form.batch) });
      toast("Student created", "success");
      setShowForm(false);
      setForm({ student_id: "", full_name: "", batch: "", department: "Textile Engineering", session: "", password: "student12345", dining_active: true });
      load();
    } catch (err) {
      toast(err.response?.data?.detail || JSON.stringify(err.response?.data) || "Failed", "error");
    }
  };

  const toggle = async (s) => {
    try {
      await api.post(`/admin/students/${s.id}/toggle_dining/`);
      toast("Updated", "success");
      load();
    } catch (err) { toast("Failed", "error"); }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-display font-bold">Students</h2>
        <button className="btn-primary" onClick={() => setShowForm(!showForm)}>{showForm ? "Cancel" : "Add student"}</button>
      </div>

      {showForm && (
        <form onSubmit={save} className="card p-5 grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          <div><label className="label">Student ID</label><input className="input" value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })} required /></div>
          <div><label className="label">Full name</label><input className="input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required /></div>
          <div><label className="label">Batch</label>
            <select className="input" value={form.batch} onChange={(e) => setForm({ ...form, batch: e.target.value })} required>
              <option value="">Select</option>
              {batches.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
            </select>
          </div>
          <div><label className="label">Department</label><input className="input" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} /></div>
          <div><label className="label">Session</label><input className="input" value={form.session} onChange={(e) => setForm({ ...form, session: e.target.value })} /></div>
          <div><label className="label">Password</label><input className="input" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required /></div>
          <div className="sm:col-span-2 lg:col-span-3"><button className="btn-primary">Create student</button></div>
        </form>
      )}

      <div className="flex gap-3">
        <input className="input" placeholder="Search by ID or name" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className="input w-48" value={batch} onChange={(e) => setBatch(e.target.value)}>
          <option value="">All batches</option>
          {batches.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
        </select>
        <button className="btn-secondary" onClick={load}>Filter</button>
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600">
            <tr><th className="p-3 text-left">Student ID</th><th className="p-3 text-left">Name</th><th className="p-3 text-left">Batch</th><th className="p-3 text-left">Department</th><th className="p-3 text-left">Dining</th><th className="p-3 text-left">Actions</th></tr>
          </thead>
          <tbody>
            {(list.results || list).map((s) => (
              <tr key={s.id} className="border-t border-ink-100">
                <td className="p-3 font-semibold">{s.student_id}</td>
                <td className="p-3">{s.full_name}</td>
                <td className="p-3">{s.batch_name}</td>
                <td className="p-3 text-ink-500">{s.department}</td>
                <td className="p-3"><span className={`badge ${s.dining_active ? "bg-brand-100 text-brand-700" : "bg-red-100 text-red-700"}`}>{s.dining_active ? "Active" : "Inactive"}</span></td>
                <td className="p-3"><button className="text-xs font-semibold text-brand-700" onClick={() => toggle(s)}>{s.dining_active ? "Deactivate" : "Activate"}</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
