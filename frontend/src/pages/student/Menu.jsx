import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";

export default function Menu() {
  const [menus, setMenus] = useState([]);
  const [date, setDate] = useState("");
  useEffect(() => {
    const q = date ? `?date=${date}` : "";
    api.get(`/student/menu/${q}`).then((r) => setMenus(r.data));
  }, [date]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-display font-bold">Menus</h2>
        <input type="date" className="input w-auto" value={date} onChange={(e) => setDate(e.target.value)} />
      </div>
      {menus.length === 0 && <div className="card p-8 text-center text-ink-400">No published menus.</div>}
      <div className="grid md:grid-cols-2 gap-4">
        {menus.map((m) => (
          <div key={m.id} className="card p-5">
            <div className="flex justify-between items-center mb-2">
              <div className="font-display font-bold">{m.date}</div>
              <span className="badge bg-brand-100 text-brand-700">{m.meal_type.name}</span>
            </div>
            {m.description && <p className="text-sm text-ink-500 mb-2">{m.description}</p>}
            <ul className="space-y-1">
              {m.items.map((i) => (
                <li key={i.id} className="text-sm flex gap-2">
                  <span className="text-brand-600">•</span>
                  <span><span className="font-medium">{i.name}</span>{i.description ? ` — ${i.description}` : ""}</span>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
