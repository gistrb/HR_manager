import { NavLink } from "react-router-dom";
import { LayoutDashboard, Users, ClipboardList, Calendar, BarChart3, Settings, LogOut, User, GitBranch } from "lucide-react";
import { useEmployee } from "../context/EmployeeContext";

const ALL_NAV_ITEMS = {
  dashboard: { to: "/", icon: LayoutDashboard, label: "Dashboard", roles: ["admin", "manager", "employee"] },
  employees: { to: "/employees", icon: Users, label: "Employees", roles: ["admin", "manager", "employee"] },
  attendance: { to: "/attendance", icon: ClipboardList, label: "Attendance", roles: ["admin", "manager", "employee"] },
  leave: { to: "/leave", icon: Calendar, label: "Leave Mgmt", roles: ["admin", "manager", "employee"] },
  orgchart: { to: "/org-chart", icon: GitBranch, label: "Org Chart", roles: ["admin", "manager"] },
  reports: { to: "/reports", icon: BarChart3, label: "Reports", roles: ["admin"] },
  settings: { to: "/settings", icon: Settings, label: "Settings", roles: ["admin", "manager", "employee"] },
};

const ROLE_BADGES = {
  admin: "bg-purple-500/10 text-purple-400 border-purple-500/30",
  manager: "bg-blue-500/10 text-blue-400 border-blue-500/30",
  employee: "bg-slate-500/10 text-slate-400 border-slate-500/30",
};

export default function Sidebar() {
  const { employee, logout } = useEmployee();
  const role = employee?.role || "employee";
  const navItems = Object.values(ALL_NAV_ITEMS).filter((item) => item.roles.includes(role));

  return (
    <aside className="flex w-60 shrink-0 flex-col border-r border-slate-700 bg-slate-900">
      <div className="flex items-center gap-3 border-b border-slate-700 px-5 py-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white">
          <User size={20} />
        </div>
        <div>
          <h1 className="text-sm font-semibold text-slate-100">HR Manager</h1>
          <p className="text-xs text-slate-400">v1.0</p>
        </div>
      </div>

      <nav className="flex-1 space-y-0.5 p-3">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? "bg-indigo-600/20 text-indigo-400"
                  : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
              }`
            }
          >
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-slate-700 p-4">
        {employee ? (
          <div className="space-y-3">
            <div>
              <p className="text-sm font-medium text-slate-200 truncate">
                {employee.name}
              </p>
              <p className="text-xs text-slate-500">{employee.employee_code}</p>
            </div>
            <div
              className={`inline-block rounded-md border px-2 py-0.5 text-xs font-medium ${ROLE_BADGES[employee.role] || ROLE_BADGES.employee}`}
            >
              {employee.role}
            </div>
            <button
              onClick={logout}
              className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-xs text-slate-500 hover:bg-slate-800 hover:text-slate-300 transition"
            >
              <LogOut size={14} />
              Sign out
            </button>
          </div>
        ) : (
          <div className="space-y-2">
            <p className="text-xs text-slate-500">Not signed in</p>
            <p className="text-xs text-slate-600">
              Set your employee code to start
            </p>
          </div>
        )}
      </div>
    </aside>
  );
}
