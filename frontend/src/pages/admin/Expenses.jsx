import React, { useEffect, useState } from "react";
import { api, money } from "../../lib/api";
import { useToast } from "../../components/Toast";

export default function Expenses() {
  const toast = useToast();
  const [list, setList] = useState({ results: [] });
  const [cats, setCats] = useState([]);
  const [form, setForm] = useState({ date: "", category: "", description: "", items: [{ name: "", quantity: 1, unit: "kg", unit_price: "" }] });
  const load = () => api.get("/admin/expenses/").then((r) => setList(r.data));
  useEffect(() => { load(); api.get("/admin/expense-categories/").then((r) => setCats(r)); }, []);
  const addItem = () => setForm({ ...form, items: [...form.items, { name: "", quantity: 1, unit: "kg", unit_price: "" }] });
  const save = async (e) => {
    e.preventDefault();
    try {
      await api.post("/admin/expenses/", { date: form.date, category: Number(form.category), description: form.description, items: form.items.map((i) => ({ ...i, quantity: Number(i.quantity), unit_price: Number(i.unit_price) })) });
      toast("Expense recorded", "success");
      setForm({ date: "", category: "", description: "", items: [{ name: "", quantity: 1, unit: "kg", unit_price: "" }] });
      load();
    } catch (err) { toast(err.response?.data?.detail || JSON.stringify(err.response?.data) || "Failed", "error"); }
  };
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-display font-bold">Bazar & Expenses</h2>
      <form onSubmit={save} className="card p-5 space-y-3">
        <div className="grid sm:grid-cols-3 gap-3">
          <div><label className="label">Date</label><input type="date" className="input" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} required /></div>
          <div><label className="label">Category</label>
            <select className="input" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} required>
              <option value="">Select</option>
              {cats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
          <div><label className="label">Description</label><input className="input" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
        </div>
        <div className="space-y-2">
          <div className="text-sm font-semibold">Items</div>
          {form.items.map((it, i) => (
            <div key={i} className="grid grid-cols-4 gap-2">
              <input className="input" placeholder="Item" value={it.name} onChange={(e) => { const items=[...form.items]; items[i].name=e.target.value; setForm({...form,items}); }} required />
              <input type="number" step="0.001" className="input" placeholder="Qty" value={it.quantity} onChange={(e) => { const items=[...form.items]; items[i].quantity=e.target.value; setForm({...form,items}); }} required />
              <input className="input" placeholder="Unit" value={it.unit} onChange={(e) => { const items=[...form.items]; items[i].unit=e.target.value; setForm({...form,items}); }} />
              <input type="number" step="0.01" className="input" placeholder="Unit price" value={it.unit_price} onChange={(e) => { const items=[...form.items]; items[i].unit_price=e.target.value; setForm({...form,items}); }} required />
            </div>
          ))}
          <button type="button" className="text-sm text-brand-700 font-semibold" onClick={addItem}>+ Add item</button>
        </div>
        <button className="btn-primary">Record expense</button>
      </form>
      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600"><tr><th className="p-3 text-left">Date</th><th className="p-3 text-left">Category</th><th className="p-3 text-left">Total</th><th className="p-3 text-left">Items</th></tr></thead>
          <tbody>
            {(list.results || []).map((e) => (
              <tr key={e.id} className="border-t border-ink-100">
                <td className="p-3">{e.date}</td><td className="p-3">{e.category_name}</td>
                <td className="p-3 font-semibold">{money(e.total_amount)}</td>
                <td className="p-3 text-ink-500">{e.items.map((i) => `${i.name} (${i.quantity}${i.unit})`).join(", ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
