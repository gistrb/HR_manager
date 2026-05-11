import { useEmployee } from "../context/EmployeeContext";
import { Settings as SettingsIcon } from "lucide-react";

export default function Settings() {
  const { employee } = useEmployee();

  return (
    <div className="p-6 space-y-6">
      <h2 className="text-lg font-semibold text-slate-100">Settings</h2>

      <div className="rounded-xl border border-slate-700 bg-slate-900 p-6 max-w-md">
        <div className="flex items-center gap-3 mb-4">
          <SettingsIcon size={20} className="text-slate-400" />
          <h3 className="text-sm font-semibold text-slate-200">Profile Settings</h3>
        </div>
        <div className="space-y-3 text-sm">
          <div>
            <p className="text-xs text-slate-500">Name</p>
            <p className="text-slate-200">{employee?.name}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Employee Code</p>
            <p className="text-slate-200">{employee?.employee_code}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Role</p>
            <p className="text-slate-200 capitalize">{employee?.role}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Department</p>
            <p className="text-slate-200">{employee?.department}</p>
          </div>
        </div>
      </div>

      <p className="text-xs text-slate-600">More settings coming soon.</p>
    </div>
  );
}
