import { useState, useEffect } from "react";
import { useParams, Link } from "react-router-dom";
import { useEmployee } from "../context/EmployeeContext";
import { api } from "../services/django";
import { ArrowLeft, Mail, Building, Briefcase, UserCheck } from "lucide-react";

export default function EmployeeDetail() {
  const { code } = useParams();
  const { employee } = useEmployee();
  const [emp, setEmp] = useState(null);
  const [tab, setTab] = useState("overview");
  const [attendance, setAttendance] = useState([]);
  const [leaves, setLeaves] = useState([]);
  const [balances, setBalances] = useState([]);

  useEffect(() => {
    if (!employee) return;
    api(employee.employee_code).get(`employees/${code}/`).then(setEmp).catch(() => {});

    const month = new Date().toISOString().slice(0, 7);
    api(employee.employee_code).get(`attendance/?employee_code=${code}&month=${month}`).then(setAttendance).catch(() => {});
    api(employee.employee_code).get(`leaves/?employee_code=${code}`).then(setLeaves).catch(() => {});
    api(employee.employee_code).get(`balances/?employee_code=${code}`).then(setBalances).catch(() => {});
  }, [code, employee]);

  if (!emp) return <div className="p-8 text-slate-400">Loading...</div>;

  const tabs = ["overview", "attendance", "leaves", "balances"];

  return (
    <div className="p-6 space-y-6">
      <Link to="/employees" className="inline-flex items-center gap-1 text-sm text-slate-400 hover:text-slate-200 transition">
        <ArrowLeft size={14} /> Back to Employees
      </Link>

      <div className="flex items-start gap-6">
        <div className="flex h-20 w-20 items-center justify-center rounded-xl bg-indigo-600/20 text-2xl font-bold text-indigo-400">
          {emp.first_name[0]}{emp.last_name[0]}
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-100">{emp.first_name} {emp.last_name}</h1>
          <p className="text-sm text-slate-400">{emp.employee_code} — {emp.designation}</p>
          <div className="mt-2 flex flex-wrap gap-3 text-xs text-slate-400">
            <span className="flex items-center gap-1"><Mail size={12} /> {emp.email}</span>
            <span className="flex items-center gap-1"><Building size={12} /> {emp.department}</span>
            <span className="flex items-center gap-1"><Briefcase size={12} /> {emp.role}</span>
            <span className="flex items-center gap-1"><UserCheck size={12} /> {emp.is_active ? "Active" : "Inactive"}</span>
          </div>
        </div>
      </div>

      <div className="flex gap-1 rounded-lg bg-slate-900 p-1 w-fit">
        {tabs.map((t) => (
          <button key={t} onClick={() => setTab(t)}
            className={`rounded-md px-4 py-1.5 text-sm font-medium capitalize transition ${
              tab === t ? "bg-indigo-600 text-white" : "text-slate-400 hover:text-slate-200"
            }`}>{t}</button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="grid grid-cols-2 gap-4 max-w-lg">
          <div className="rounded-lg bg-slate-900 p-3"><p className="text-xs text-slate-500">Department</p><p className="text-sm text-slate-200">{emp.department}</p></div>
          <div className="rounded-lg bg-slate-900 p-3"><p className="text-xs text-slate-500">Designation</p><p className="text-sm text-slate-200">{emp.designation}</p></div>
          <div className="rounded-lg bg-slate-900 p-3"><p className="text-xs text-slate-500">Role</p><p className="text-sm text-slate-200 capitalize">{emp.role}</p></div>
          <div className="rounded-lg bg-slate-900 p-3"><p className="text-xs text-slate-500">Manager</p><p className="text-sm text-slate-200">{emp.manager_code || "—"}</p></div>
          <div className="rounded-lg bg-slate-900 p-3"><p className="text-xs text-slate-500">Date Joined</p><p className="text-sm text-slate-200">{emp.date_joined}</p></div>
          <div className="rounded-lg bg-slate-900 p-3"><p className="text-xs text-slate-500">Status</p><p className="text-sm text-slate-200">{emp.is_active ? "Active" : "Inactive"}</p></div>
        </div>
      )}

      {tab === "attendance" && (
        <div className="rounded-xl border border-slate-700 overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-700 bg-slate-800/50 text-left text-xs text-slate-400 uppercase">
                <th className="px-4 py-3">Date</th><th className="px-4 py-3">Status</th><th className="px-4 py-3">Check In</th><th className="px-4 py-3">Check Out</th>
              </tr>
            </thead>
            <tbody>
              {attendance.map((a) => (
                <tr key={a.id} className="border-b border-slate-800">
                  <td className="px-4 py-3 text-slate-200">{a.date}</td>
                  <td className="px-4 py-3">
                    <span className={`rounded px-2 py-0.5 text-xs ${
                      a.status === "present" ? "bg-emerald-500/10 text-emerald-400" :
                      a.status === "absent" ? "bg-red-500/10 text-red-400" :
                      a.status === "late" ? "bg-amber-500/10 text-amber-400" :
                      "bg-slate-500/10 text-slate-400"
                    }`}>{a.status}</span>
                  </td>
                  <td className="px-4 py-3 text-slate-400">{a.check_in ? new Date(a.check_in).toLocaleTimeString() : "—"}</td>
                  <td className="px-4 py-3 text-slate-400">{a.check_out ? new Date(a.check_out).toLocaleTimeString() : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "leaves" && (
        <div className="rounded-xl border border-slate-700 overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-700 bg-slate-800/50 text-left text-xs text-slate-400 uppercase">
                <th className="px-4 py-3">Type</th><th className="px-4 py-3">Dates</th><th className="px-4 py-3">Reason</th><th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {leaves.map((l) => (
                <tr key={l.id} className="border-b border-slate-800">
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
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "balances" && (
        <div className="space-y-3 max-w-md">
          {balances.map((b) => (
            <div key={b.id} className="rounded-lg bg-slate-900 p-4">
              <div className="flex justify-between mb-2">
                <span className="text-sm text-slate-200 capitalize">{b.leave_type}</span>
                <span className="text-xs text-slate-400">{b.used} / {b.total_allocated} days</span>
              </div>
              <div className="h-2 rounded-full bg-slate-800">
                <div className="h-full rounded-full bg-indigo-600 transition-all" style={{ width: `${(b.total_allocated > 0 ? (b.used / b.total_allocated) * 100 : 0)}%` }} />
              </div>
              <p className="mt-1 text-xs text-slate-500">{b.remaining} days remaining</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
