import { useEffect, useState } from "react";
import { adminApi } from "../../api/adminApi";
import { LoadingSpinner } from "../../components/common/UIPrimitives";
import { formatDateTime } from "../../utils/formatters";

export default function AuditLogsPage() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const res = await adminApi.getAuditLogs(search ? { search } : {});
      setLogs(res.results || res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">System Audit Logs</h1>
          <p className="text-sm text-slate-500">
            Tamper-evident record of administrative, financial, and verification actions.
          </p>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            load();
          }}
          className="flex gap-2"
        >
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter action, table, actor..."
            className="input-field w-56"
          />
          <button type="submit" className="btn-secondary">
            Filter
          </button>
        </form>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Actor</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Target</th>
                  <th className="px-4 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {logs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 whitespace-nowrap text-slate-500">
                      {formatDateTime(log.created_at)}
                    </td>
                    <td className="px-4 py-3 font-semibold text-slate-900">
                      {log.actor_name}
                    </td>
                    <td className="px-4 py-3 font-mono font-semibold text-brand-800">
                      {log.action}
                    </td>
                    <td className="px-4 py-3 text-slate-600">
                      {log.target_table} #{log.target_id}
                    </td>
                    <td className="px-4 py-3 text-slate-500 max-w-md truncate">
                      {log.new_values ? JSON.stringify(log.new_values) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
