import React, { useState } from "react";
import { api } from "../../lib/api";
import { useToast } from "../../components/Toast";

export default function ManualEntry() {
  const toast = useToast();
  const [form, setForm] = useState({ student_id: "", meal_date: "", meal_type: "LUNCH", reason: "" });
  const [result, setResult] = useState(null);
  const submit = async (e) => {
    e.preventDefault();
    try {
      const { data } = await api.post("/manager/manual-meal-entry/", { ...form, meal_date: form.meal_date });
      setResult(data);
      toast("Manual meal recorded", "success");
    } catch (err) { toast(err.response?.data?.detail || "Failed", "error"); }
  };
  return (
    <div className="max-w-xl space-y-4">
      <h2 className="text-2xl font-display font-bold">Manual Meal Entry</h2>
      <form onSubmit={submit} className="card p-5 space-y-3">
        <div><label className="label">Student ID</label><input className="input" value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })} required /></div>
        <div><label className="label">Meal date</label><input type="date" className="input" value={form.meal_date} onChange={(e) => setForm({ ...form, meal_date: e.target.value })} required /></div>
        <div><label className="label">Meal type</label>
          <select className="input" value={form.meal_type} onChange={(e) => setForm({ ...form, meal_type: e.target.value })}>
            <option value="LUNCH">Lunch</option><option value="DINNER">Dinner</option>
          </select>
        </div>
        <div><label className="label">Reason (required)</label><textarea className="input" rows={3} value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} required minLength={5} /></div>
        <button className="btn-primary">Record meal</button>
      </form>
      {result && <div className="card p-5 text-sm">Recorded: {result.student_id} · {result.meal_type_name} · {result.meal_date} ({result.method})</div>}
    </div>
  );
}
