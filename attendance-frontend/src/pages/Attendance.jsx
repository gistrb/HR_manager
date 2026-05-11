import { useState, useEffect } from "react";
import { useEmployee } from "../context/EmployeeContext";
import { api } from "../services/django";
import { LogIn, LogOut, ChevronLeft, ChevronRight, Download } from "lucide-react";

export default function Attendance() {
  const { employee } = useEmployee();
  const [records, setRecords] = useState([]);
  const [todayRecord, setTodayRecord] = useState(null);
  const [loading, setLoading] = useState(true);
  const [month, setMonth] = useState(new Date().toISOString().slice(0, 7));
  const [checking, setChecking] = useState(false);

  const fetchToday = async () => {
    if (!employee) return;
    try {
      const data = await api(employee.employee_code).get("attendance/today/");
      setTodayRecord(data.find((r) => r.employee_code === employee.employee_code) || null);
    } catch {}
  };

  const fetchRecords = async () => {
    if (!employee) return;
    setLoading(true);
    try {
      const data = await api(employee.employee_code).get(`attendance/?month=${month}`);
      setRecords(data);
    } catch {} finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchToday(); fetchRecords(); }, [employee, month]);

  const handleCheckIn = async () => {
    setChecking(true);
    try {
      await api(employee.employee_code).post("attendance/checkin/");
      fetchToday();
      fetchRecords();
    } catch (err) { alert(err.message); }
    setChecking(false);
  };

  const handleCheckOut = async () => {
    setChecking(true);
    try {
      await api(employee.employee_code).post("attendance/checkout/");
      fetchToday();
      fetchRecords();
    } catch (err) { alert(err.message); }
    setChecking(false);
  };

  const prevMonth = () => {
    const [y, m] = month.split("-").map(Number);
    const d = new Date(y, m - 2, 1);
    setMonth(d.toISOString().slice(0, 7));
  };

  const nextMonth = () => {
    const [y, m] = month.split("-").map(Number);
    const d = new Date(y, m, 1);
    setMonth(d.toISOString().slice(0, 7));
  };

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-100">Attendance</h2>
        <div className="flex gap-2">
          <a
            href={`${import.meta.env.VITE_DJANGO_URL || "http://localhost:8000"}/api/public/export/?type=attendance&month=${month}&employee_code=${employee.employee_code}`}
            target="_blank" rel="noreferrer"
            className="flex items-center gap-1.5 rounded-lg bg-slate-700 px-3 py-2 text-sm font-medium text-slate-300 hover:bg-slate-600 transition"
          >
            <Download size={16} /> Export
          </a>
          {!todayRecord?.check_in ? (
            <button onClick={handleCheckIn} disabled={checking}
              className="flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50 transition">
              <LogIn size={16} /> Check In
            </button>
          ) : !todayRecord?.check_out ? (
            <button onClick={handleCheckOut} disabled={checking}
              className="flex items-center gap-1.5 rounded-lg bg-amber-600 px-3 py-2 text-sm font-medium text-white hover:bg-amber-500 disabled:opacity-50 transition">
              <LogOut size={16} /> Check Out
            </button>
          ) : (
            <span className="rounded-lg bg-slate-800 px-3 py-2 text-sm text-slate-400">Done for today</span>
          )}
        </div>
      </div>

      {todayRecord && (
        <div className="grid grid-cols-3 gap-4">
          <div className="rounded-xl bg-slate-900 p-4"><p className="text-xs text-slate-500">Status</p><p className="text-lg font-semibold text-emerald-400 capitalize">{todayRecord.status}</p></div>
          <div className="rounded-xl bg-slate-900 p-4"><p className="text-xs text-slate-500">Check In</p><p className="text-lg font-semibold text-slate-200">{todayRecord.check_in ? new Date(todayRecord.check_in).toLocaleTimeString() : "—"}</p></div>
          <div className="rounded-xl bg-slate-900 p-4"><p className="text-xs text-slate-500">Check Out</p><p className="text-lg font-semibold text-slate-200">{todayRecord.check_out ? new Date(todayRecord.check_out).toLocaleTimeString() : "—"}</p></div>
        </div>
      )}

      <div className="flex items-center gap-3">
        <button onClick={prevMonth} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800"><ChevronLeft size={18} /></button>
        <span className="text-sm font-medium text-slate-200">{month}</span>
        <button onClick={nextMonth} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800"><ChevronRight size={18} /></button>
      </div>

      {loading ? (
        <p className="text-slate-400">Loading...</p>
      ) : (
        <div className="rounded-xl border border-slate-700 overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-700 bg-slate-800/50 text-left text-xs text-slate-400 uppercase">
                <th className="px-4 py-3">Date</th>
                {(employee?.role === "admin" || employee?.role === "manager") && <th className="px-4 py-3">Employee</th>}
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Check In</th>
                <th className="px-4 py-3">Check Out</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id} className="border-b border-slate-800 hover:bg-slate-800/30">
                  <td className="px-4 py-3 text-slate-200">{r.date}</td>
                  {(employee?.role === "admin" || employee?.role === "manager") && <td className="px-4 py-3 text-slate-400">{r.employee_code}</td>}
                  <td className="px-4 py-3">
                    <span className={`rounded px-2 py-0.5 text-xs ${
                      r.status === "present" ? "bg-emerald-500/10 text-emerald-400" :
                      r.status === "absent" ? "bg-red-500/10 text-red-400" :
                      r.status === "late" ? "bg-amber-500/10 text-amber-400" :
                      "bg-slate-500/10 text-slate-400"
                    }`}>{r.status}</span>
                  </td>
                  <td className="px-4 py-3 text-slate-400">{r.check_in ? new Date(r.check_in).toLocaleTimeString() : "—"}</td>
                  <td className="px-4 py-3 text-slate-400">{r.check_out ? new Date(r.check_out).toLocaleTimeString() : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
