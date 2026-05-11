import { useState, useEffect } from "react";
import { useEmployee } from "../context/EmployeeContext";
import { api } from "../services/django";
import { Plus, Check, X, Trash2, Download } from "lucide-react";

export default function LeaveManagement() {
  const { employee } = useEmployee();
  const [tab, setTab] = useState("my");
  const [myLeaves, setMyLeaves] = useState([]);
  const [pendingLeaves, setPendingLeaves] = useState([]);
  const [balances, setBalances] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ leave_type: "casual", start_date: "", end_date: "", reason: "" });

  const fetch = async () => {
    if (!employee) return;
    setLoading(true);
    try {
      const [leaves, pend, bal] = await Promise.all([
        api(employee.employee_code).get("leaves/"),
        api(employee.employee_code).get("leaves/?status=pending"),
        api(employee.employee_code).get("balances/"),
      ]);
      setMyLeaves(leaves);
      setPendingLeaves(pend);
      setBalances(bal);
    } catch {} finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetch(); }, [employee]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await api(employee.employee_code).post("leaves/", form);
      setShowForm(false);
      setForm({ leave_type: "casual", start_date: "", end_date: "", reason: "" });
      fetch();
    } catch (err) { alert(err.message); }
  };

  const handleApprove = async (id) => {
    try { await api(employee.employee_code).post(`leaves/${id}/approve/`); fetch(); }
    catch (err) { alert(err.message); }
  };

  const handleReject = async (id) => {
    const reason = prompt("Rejection reason:");
    if (!reason) return;
    try { await api(employee.employee_code).post(`leaves/${id}/reject/`, { reason }); fetch(); }
    catch (err) { alert(err.message); }
  };

  const handleCancel = async (id) => {
    if (!confirm("Cancel this leave?")) return;
    try { await api(employee.employee_code).delete(`leaves/${id}/`); fetch(); }
    catch (err) { alert(err.message); }
  };

  return (
    <div className="p-6 space-y-6">
      <h2 className="text-lg font-semibold text-slate-100">Leave Management</h2>

      <div className="flex items-center gap-2">
        <a
          href={`${import.meta.env.VITE_DJANGO_URL || "http://localhost:8000"}/api/public/export/?type=leave&employee_code=${employee.employee_code}`}
          target="_blank" rel="noreferrer"
          className="flex items-center gap-1.5 rounded-lg bg-slate-700 px-3 py-2 text-sm font-medium text-slate-300 hover:bg-slate-600 transition"
        >
          <Download size={16} /> Export
        </a>
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        {balances.map((b) => (
          <div key={b.id} className="rounded-xl border border-slate-700 bg-slate-900 p-4">
            <p className="text-xs text-slate-400 capitalize">{b.leave_type}</p>
            <p className="mt-1 text-2xl font-bold text-indigo-400">{b.remaining}</p>
            <p className="text-xs text-slate-500">of {b.total_allocated} days</p>
          </div>
        ))}
      </div>

      <div className="flex items-center gap-4">
        <div className="flex gap-1 rounded-lg bg-slate-900 p-1">
          <button onClick={() => setTab("my")}
            className={`rounded-md px-4 py-1.5 text-sm font-medium transition ${
              tab === "my" ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-slate-200"
            }`}>My Leaves</button>
          {(employee?.role === "manager" || employee?.role === "admin") && (
            <button onClick={() => setTab("pending")}
              className={`rounded-md px-4 py-1.5 text-sm font-medium transition ${
                tab === "pending" ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-slate-200"
              }`}>Pending Approvals</button>
          )}
        </div>
        <button onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-500 transition">
          <Plus size={16} /> New Request
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="rounded-xl border border-slate-700 bg-slate-900 p-4 space-y-3 max-w-md">
          <h3 className="text-sm font-semibold text-slate-200">New Leave Request</h3>
          <select value={form.leave_type} onChange={(e) => setForm({ ...form, leave_type: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 outline-none focus:border-indigo-500">
            <option value="sick">Sick</option>
            <option value="casual">Casual</option>
            <option value="annual">Annual</option>
            <option value="unpaid">Unpaid</option>
          </select>
          <input type="date" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 outline-none focus:border-indigo-500" />
          <input type="date" value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 outline-none focus:border-indigo-500" />
          <textarea placeholder="Reason..." value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })}
            className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 outline-none focus:border-indigo-500" rows={2} />
          <button type="submit" className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500">Submit</button>
        </form>
      )}

      {loading ? (
        <p className="text-slate-400">Loading...</p>
      ) : tab === "my" ? (
        <div className="rounded-xl border border-slate-700 overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-700 bg-slate-800/50 text-left text-xs text-slate-400 uppercase">
                <th className="px-4 py-3">Type</th><th className="px-4 py-3">Dates</th><th className="px-4 py-3">Reason</th><th className="px-4 py-3">Status</th><th className="px-4 py-3"></th>
              </tr>
            </thead>
            <tbody>
              {myLeaves.map((l) => (
                <tr key={l.id} className="border-b border-slate-800 hover:bg-slate-800/30">
                  <td className="px-4 py-3 text-slate-200 capitalize">{l.leave_type}</td>
                  <td className="px-4 py-3 text-slate-400">{l.start_date} → {l.end_date}</td>
                  <td className="px-4 py-3 text-slate-400 max-w-xs truncate">{l.reason}</td>
                  <td className="px-4 py-3">
                    <span className={`rounded px-2 py-0.5 text-xs ${
                      l.status === "approved" ? "bg-emerald-500/10 text-emerald-400" :
                      l.status === "rejected" ? "bg-red-500/10 text-red-400" :
                      "bg-amber-500/10 text-amber-400"
                    }`}>{l.status}</span>
                  </td>
                  <td className="px-4 py-3">
                    {l.status === "pending" && (
                      <button onClick={() => handleCancel(l.id)} className="text-slate-500 hover:text-red-400"><Trash2 size={14} /></button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="space-y-3">
          {pendingLeaves.length === 0 ? (
            <p className="text-slate-400 text-sm">No pending approvals</p>
          ) : (
            pendingLeaves.map((l) => (
              <div key={l.id} className="rounded-xl border border-slate-700 bg-slate-900 p-4 flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-slate-200">
                    {l.employee_code} — {l.leave_type} leave
                  </p>
                  <p className="text-xs text-slate-400">{l.start_date} → {l.end_date}</p>
                  <p className="text-xs text-slate-500 mt-1">{l.reason}</p>
                </div>
                <div className="flex gap-2">
                  <button onClick={() => handleApprove(l.id)}
                    className="rounded-lg bg-emerald-600 p-2 text-white hover:bg-emerald-500 transition"><Check size={16} /></button>
                  <button onClick={() => handleReject(l.id)}
                    className="rounded-lg bg-red-600 p-2 text-white hover:bg-red-500 transition"><X size={16} /></button>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
