import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { useEmployee } from "../context/EmployeeContext";
import { api } from "../services/django";
import { Plus, Search, Edit2, Trash2 } from "lucide-react";

const ROLE_BADGES = {
  admin: "bg-purple-500/10 text-purple-400",
  manager: "bg-blue-500/10 text-blue-400",
  employee: "bg-slate-500/10 text-slate-400",
};

export default function Employees() {
  const { employee } = useEmployee();
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [departments, setDepartments] = useState([]);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ employee_code: "", first_name: "", last_name: "", email: "", department: "", designation: "", role: "employee", manager: "" });

  const fetch = () => {
    if (!employee) return;
    setLoading(true);
    const params = new URLSearchParams();
    if (search) params.set("search", search);
    if (deptFilter) params.set("department", deptFilter);
    api(employee.employee_code)
      .get(`employees/?${params}`)
      .then(setEmployees)
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (!employee) return;
    api(employee.employee_code).get("employees/departments/").then(setDepartments).catch(() => {});
    fetch();
  }, [employee, search, deptFilter]);

  const handleAdd = async (e) => {
    e.preventDefault();
    try {
      await api(employee.employee_code).post("employees/", form);
      setShowAdd(false);
      setForm({ employee_code: "", first_name: "", last_name: "", email: "", department: "", designation: "", role: "employee", manager: "" });
      fetch();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleDeactivate = async (code) => {
    if (!confirm(`Deactivate ${code}?`)) return;
    try {
      await api(employee.employee_code).delete(`employees/${code}/`);
      fetch();
    } catch (err) {
      alert(err.message);
    }
  };

  return (
    <div className="p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-100">Employees ({employees.length})</h2>
        {employee?.role === "admin" && (
          <button onClick={() => setShowAdd(!showAdd)} className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-500 transition">
            <Plus size={16} /> Add
          </button>
        )}
      </div>

      {showAdd && (
        <form onSubmit={handleAdd} className="rounded-xl border border-slate-700 bg-slate-900 p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200">New Employee</h3>
          <div className="grid grid-cols-2 gap-3">
            {["employee_code", "first_name", "last_name", "email", "department", "designation"].map((f) => (
              <input key={f} placeholder={f.replace("_", " ")} value={form[f]} onChange={(e) => setForm({ ...form, [f]: e.target.value })}
                className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 outline-none focus:border-indigo-500" />
            ))}
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}
              className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 outline-none focus:border-indigo-500">
              <option value="employee">Employee</option>
              <option value="manager">Manager</option>
              <option value="admin">Admin</option>
            </select>
            <input placeholder="manager code (optional)" value={form.manager} onChange={(e) => setForm({ ...form, manager: e.target.value })}
              className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-slate-100 outline-none focus:border-indigo-500" />
          </div>
          <button type="submit" className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500">Create</button>
        </form>
      )}

      <div className="flex gap-3">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search by name, code, email..."
            className="w-full rounded-lg border border-slate-700 bg-slate-900 pl-9 pr-3 py-2 text-sm text-slate-100 outline-none focus:border-indigo-500" />
        </div>
        <select value={deptFilter} onChange={(e) => setDeptFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100 outline-none focus:border-indigo-500">
          <option value="">All Departments</option>
          {departments.map((d) => <option key={d} value={d}>{d}</option>)}
        </select>
      </div>

      {loading ? (
        <p className="text-slate-400">Loading...</p>
      ) : (
        <div className="rounded-xl border border-slate-700 overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-700 bg-slate-800/50 text-left text-xs text-slate-400 uppercase">
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">Designation</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3"></th>
              </tr>
            </thead>
            <tbody>
              {employees.map((emp) => (
                <tr key={emp.employee_code} className="border-b border-slate-800 hover:bg-slate-800/30 transition">
                  <td className="px-4 py-3 font-mono text-indigo-400">
                    <Link to={`/employees/${emp.employee_code}`} className="hover:underline">{emp.employee_code}</Link>
                  </td>
                  <td className="px-4 py-3 text-slate-200">{emp.first_name} {emp.last_name}</td>
                  <td className="px-4 py-3 text-slate-400">{emp.department}</td>
                  <td className="px-4 py-3 text-slate-400">{emp.designation}</td>
                  <td className="px-4 py-3">
                    <span className={`rounded px-2 py-0.5 text-xs font-medium ${ROLE_BADGES[emp.role] || ""}`}>{emp.role}</span>
                  </td>
                  <td className="px-4 py-3">
                    <span className={`rounded px-2 py-0.5 text-xs ${emp.is_active ? "bg-emerald-500/10 text-emerald-400" : "bg-red-500/10 text-red-400"}`}>
                      {emp.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    {employee?.role === "admin" && (
                      <button onClick={() => handleDeactivate(emp.employee_code)} className="text-slate-500 hover:text-red-400 transition">
                        <Trash2 size={14} />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
