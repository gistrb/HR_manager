import { Outlet } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import NotificationBell from "../components/NotificationBell";
import FloatingAgent from "../components/FloatingAgent";
import { useEmployee } from "../context/EmployeeContext";

export default function AppLayout() {
  const { employee } = useEmployee();

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-950">
      <Sidebar />
      <main className="flex flex-1 flex-col min-w-0">
        <header className="flex items-center gap-3 border-b border-slate-700 bg-slate-900 px-6 py-4">
          <div className="h-2 w-2 rounded-full bg-emerald-400" />
          <span className="text-sm font-medium text-slate-200">HR Management</span>
          <div className="ml-auto flex items-center gap-3">
            <span className="text-xs text-slate-500">
              {employee ? `${employee.name} (${employee.employee_code})` : "Not signed in"}
            </span>
            <NotificationBell />
          </div>
        </header>
        <div className="flex-1 overflow-y-auto">
          <Outlet />
        </div>
      </main>
      <FloatingAgent />
    </div>
  );
}
