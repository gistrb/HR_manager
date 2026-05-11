import { useState, useEffect } from "react";
import { useEmployee } from "../context/EmployeeContext";
import { api } from "../services/django";
import { Users, UserCheck, Clock, FileText, TrendingUp } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";

const COLORS = ["#6366f1", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6"];

export default function Dashboard() {
  const { employee } = useEmployee();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!employee) return;
    setLoading(true);
    api(employee.employee_code)
      .get("dashboard/")
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [employee]);

  if (loading) return <div className="p-8 text-slate-400">Loading dashboard...</div>;
  if (!data) return <div className="p-8 text-slate-400">Failed to load</div>;

  const stats = [
    ...(employee?.role === "admin" ? [{ label: "Total Employees", value: data.total_employees, icon: Users, color: "text-indigo-400", bg: "bg-indigo-500/10" }] : []),
    { label: "Present Today", value: data.present_today, icon: UserCheck, color: "text-emerald-400", bg: "bg-emerald-500/10" },
    ...(employee?.role !== "employee" ? [{ label: "Absent Today", value: data.absent_today, icon: Clock, color: "text-red-400", bg: "bg-red-500/10" }] : []),
    { label: "Pending Leaves", value: data.pending_leaves, icon: FileText, color: "text-amber-400", bg: "bg-amber-500/10" },
  ];

  const pieData = data.my_balance?.map((b) => ({ name: b.type, value: b.remaining })) || [];
  const hasCharts = data.attendance_last_7?.length > 0;

  return (
    <div className="p-6 space-y-6">
      <h2 className="text-lg font-semibold text-slate-100">Dashboard</h2>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map(({ label, value, icon: Icon, color, bg }) => (
          <div key={label} className="rounded-xl border border-slate-700 bg-slate-900 p-5">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs text-slate-400">{label}</p>
                <p className="mt-1 text-2xl font-bold text-slate-100">{value}</p>
              </div>
              <div className={`flex h-10 w-10 items-center justify-center rounded-lg ${bg}`}>
                <Icon size={20} className={color} />
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {hasCharts && (
          <div className="rounded-xl border border-slate-700 bg-slate-900 p-5">
            <h3 className="mb-4 text-sm font-semibold text-slate-200">Attendance (Last 7 Days)</h3>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={data.attendance_last_7}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="date" tick={{ fill: "#94a3b8", fontSize: 11 }} tickFormatter={(v) => v.slice(5)} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8 }} />
                <Bar dataKey="present" fill="#6366f1" name="Present" />
                <Bar dataKey="absent" fill="#ef4444" name="Absent" />
                <Bar dataKey="late" fill="#f59e0b" name="Late" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}

        {pieData.length > 0 && (
          <div className="rounded-xl border border-slate-700 bg-slate-900 p-5">
            <h3 className="mb-4 text-sm font-semibold text-slate-200">Your Leave Balance</h3>
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={60} outerRadius={90} paddingAngle={3} dataKey="value">
                  {pieData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8 }} />
              </PieChart>
            </ResponsiveContainer>
            <div className="mt-2 flex flex-wrap justify-center gap-4">
              {pieData.map((d, i) => (
                <div key={d.name} className="flex items-center gap-1.5 text-xs text-slate-400">
                  <span className="h-2.5 w-2.5 rounded-sm" style={{ background: COLORS[i % COLORS.length] }} />
                  {d.name}: {d.value}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {data.recent_activity?.length > 0 && (
        <div className="rounded-xl border border-slate-700 bg-slate-900 p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-200">Recent Activity</h3>
          <div className="space-y-2">
            {data.recent_activity.slice(0, 8).map((a, i) => (
              <div key={i} className="flex items-center justify-between rounded-lg bg-slate-800/50 px-3 py-2">
                <div className="flex items-center gap-2">
                  <span className={`inline-block rounded px-1.5 py-0.5 text-[10px] font-medium ${
                    a.action === "APPROVE" ? "bg-emerald-500/20 text-emerald-400" :
                    a.action === "REJECT" ? "bg-red-500/20 text-red-400" :
                    a.action === "CREATE" ? "bg-blue-500/20 text-blue-400" :
                    "bg-slate-500/20 text-slate-400"
                  }`}>{a.action}</span>
                  <span className="text-xs text-slate-300">{a.object_repr}</span>
                </div>
                <span className="text-[10px] text-slate-500">{new Date(a.timestamp).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
