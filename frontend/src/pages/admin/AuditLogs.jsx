import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";

export default function AuditLogs() {
  const [list, setList] = useState({ results: [] });
  useEffect(() => { api.get("/admin/audit-logs/").then((r) => setList(r.data)); }, []);
  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-display font-bold">Audit Logs</h2>
      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-ink-50 text-ink-600"><tr><th className="p-3 text-left">Time</th><th className="p-3 text-left">User</th><th className="p-3 text-left">Action</th><th className="p-3 text-left">Model</th><th className="p-3 text-left">Object</th></tr></thead>
          <tbody>
            {(list.results || []).map((l) => (
              <tr key={l.id} className="border-t border-ink-100">
                <td className="p-3 text-ink-500">{new Date(l.created_at).toLocaleString()}</td>
                <td className="p-3">{l.user}</td>
                <td className="p-3 font-semibold">{l.action}</td>
                <td className="p-3">{l.model_name}</td>
                <td className="p-3 text-ink-500">{l.object_id}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
