import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useToast } from "../../components/Toast";

export default function Menus() {
  const toast = useToast();
  const [list, setList] = useState([]);
  const [mealTypes, setMealTypes] = useState([]);
  const [form, setForm] = useState({ date: "", meal_type_id: "", description: "", is_published: false, items: [{ name: "", description: "" }] });

  const load = () => api.get("/admin/menus/").then((r) => setList(r.data.results || r.data));
  useEffect(() => {
    load();
    api.get("/admin/meal-types/").then((r) => setMealTypes(r.data)).catch(() => {});
  }, []);

  const addItem = () => setForm({ ...form, items: [...form.items, { name: "", description: "" }] });
  const save = async (e) => {
    e.preventDefault();
    try {
      await api.post("/admin/menus/", { ...form, meal_type_id: Number(form.meal_type_id) });
      toast("Menu created", "success");
      setForm({ date: "", meal_type_id: "", description: "", is_published: false, items: [{ name: "", description: "" }] });
      load();
    } catch (err) { toast(err.response?.data?.detail || JSON.stringify(err.response?.data) || "Failed", "error"); }
  };
  const publish = async (id) => {
    try { await api.post(`/admin/menus/${id}/publish/`); toast("Published", "success"); load(); }
    catch (err) { toast("Failed", "error"); }
  };
  const remove = async (id) => {
    try { await api.delete(`/admin/menus/${id}/`); toast("Deleted", "success"); load(); }
    catch (err) { toast(err.response?.data?.detail || "Failed", "error"); }
  };

  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-display font-bold">Menus</h2>
      <form onSubmit={save} className="card p-5 space-y-3">
        <div className="grid sm:grid-cols-3 gap-3">
          <div><label className="label">Date</label><input type="date" className="input" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} required /></div>
          <div>
            <label className="label">Meal type</label>
            <select className="input" value={form.meal_type_id} onChange={(e) => setForm({ ...form, meal_type_id: e.target.value })} required>
              <option value="">Select</option>
              {mealTypes.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
            </select>
          </div>
          <div><label className="label">Description</label><input className="input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
        </div>
        <div className="space-y-2">
          <div className="text-sm font-semibold">Items</div>
          {form.items.map((it, i) => (
            <div key={i} className="grid sm:grid-cols-2 gap-2">
              <input className="input" placeholder="Item name" value={it.name} onChange={(e) => { const items = [...form.items]; items[i].name = e.target.value; setForm({ ...form, items }); }} required />
              <input className="input" placeholder="Description" value={it.description} onChange={(e) => { const items = [...form.items]; items[i].description = e.target.value; setForm({ ...form, items }); }} />
            </div>
          ))}
          <button type="button" className="text-sm text-brand-700 font-semibold" onClick={addItem}>+ Add item</button>
        </div>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.is_published} onChange={(e) => setForm({ ...form, is_published: e.target.checked })} /> Publish immediately</label>
        <button className="btn-primary">Save menu</button>
      </form>

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600"><tr><th className="p-3 text-left">Date</th><th className="p-3 text-left">Meal</th><th className="p-3 text-left">Published</th><th className="p-3 text-left">Items</th><th className="p-3 text-left">Actions</th></tr></thead>
          <tbody>
            {list.map((m) => (
              <tr key={m.id} className="border-t border-ink-100">
                <td className="p-3">{m.date}</td>
                <td className="p-3">{m.meal_type.name}</td>
                <td className="p-3">{m.is_published ? "Yes" : "No"}</td>
                <td className="p-3 text-ink-500">{m.items.map((i) => i.name).join(", ")}</td>
                <td className="p-3 space-x-2">
                  {!m.is_published && <button className="text-xs font-semibold text-brand-700" onClick={() => publish(m.id)}>Publish</button>}
                  {!m.is_published && <button className="text-xs font-semibold text-red-600" onClick={() => remove(m.id)}>Delete</button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
EOF