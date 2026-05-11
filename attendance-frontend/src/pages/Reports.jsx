import { useState, useEffect } from "react";
import { useEmployee } from "../context/EmployeeContext";
import { api } from "../services/django";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";

export default function Reports() {
  const { employee } = useEmployee();
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionFilter, setActionFilter] = useState("");

  useEffect(() => {
    if (!employee || employee.role !== "admin") { setLoading(false); return; }
    setLoading(true);
    const params = actionFilter ? `?action=${actionFilter}` : "";
    api(employee.employee_code)
      .get(`audit-logs/${params}`)
      .then(setAuditLogs)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [employee, actionFilter]);

  if (!employee || employee.role !== "admin") {
    return <div className="p-8 text-slate-400">Reports are only available to administrators.</div>;
  }

  const actionCounts = auditLogs.reduce((acc, log) => {
    acc[log.action] = (acc[log.action] || 0) + 1;
    return acc;
  }, {});

  const actionChartData = Object.entries(actionCounts).map(([name, count]) => ({ name, count }));

  return (
    <div className="p-6 space-y-6">
      <h2 className="text-lg font-semibold text-slate-100">Reports & Audit</h2>

      {actionChartData.length > 0 && (
        <div className="rounded-xl border border-slate-700 bg-slate-900 p-5">
          <h3 className="mb-4 text-sm font-semibold text-slate-200">Actions Overview</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={actionChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="name" tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8 }} />
              <Bar dataKey="count" fill="#6366f1" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      <div className="flex gap-2">
        {["", "CREATE", "APPROVE", "REJECT", "CANCEL", "UPDATE"].map((a) => (
          <button key={a}
            onClick={() => setActionFilter(a)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
              actionFilter === a ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-400 hover:text-slate-200"
            }`}>{a || "All"}</button>
        ))}
      </div>

      {loading ? (
        <p className="text-slate-400">Loading...</p>
      ) : (
        <div className="rounded-xl border border-slate-700 overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-700 bg-slate-800/50 text-left text-xs text-slate-400 uppercase">
                <th className="px-4 py-3">Time</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Target</th>
              </tr>
            </thead>
            <tbody>
              {auditLogs.map((log) => (
                <tr key={log.id} className="border-b border-slate-800 hover:bg-slate-800/30">
                  <td className="px-4 py-3 text-slate-400 text-xs">{new Date(log.timestamp).toLocaleString()}</td>
                  <td className="px-4 py-3 text-slate-200">{log.actor_employee_code}</td>
                  <td className="px-4 py-3">
                    <span className={`rounded px-2 py-0.5 text-xs ${
                      log.action === "APPROVE" ? "bg-emerald-500/10 text-emerald-400" :
                      log.action === "REJECT" ? "bg-red-500/10 text-red-400" :
                      log.action === "CREATE" ? "bg-blue-500/10 text-blue-400" :
                      "bg-slate-500/10 text-slate-400"
                    }`}>{log.action}</span>
                  </td>
                  <td className="px-4 py-3 text-slate-400 text-xs">{log.object_repr}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
