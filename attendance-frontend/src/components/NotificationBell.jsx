import { useState } from "react";
import { Bell, X } from "lucide-react";
import { useEmployee } from "../context/EmployeeContext";
import { api } from "../services/django";

export default function NotificationBell() {
  const { employee } = useEmployee();
  const [open, setOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(false);

  const fetchNotifications = async () => {
    if (!employee) return;
    setLoading(true);
    try {
      const data = await api(employee.employee_code).get("notifications/?unread_only=true");
      setNotifications(data);
      setUnreadCount(data.length);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  const markAllRead = async () => {
    if (!employee) return;
    try {
      await api(employee.employee_code).post("notifications/read-all/");
      setUnreadCount(0);
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch {
      // ignore
    }
  };

  const toggle = () => {
    if (!open) fetchNotifications();
    setOpen(!open);
  };

  return (
    <div className="relative">
      <button onClick={toggle} className="relative rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-slate-200 transition">
        <Bell size={18} />
        {unreadCount > 0 && (
          <span className="absolute -top-0.5 -right-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-red-500 text-[10px] font-bold text-white">
            {unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 top-10 z-50 w-80 rounded-xl border border-slate-700 bg-slate-900 shadow-xl">
          <div className="flex items-center justify-between border-b border-slate-700 px-4 py-3">
            <h3 className="text-sm font-semibold text-slate-200">Notifications</h3>
            <div className="flex items-center gap-2">
              {unreadCount > 0 && (
                <button onClick={markAllRead} className="text-xs text-indigo-400 hover:text-indigo-300">
                  Mark all read
                </button>
              )}
              <button onClick={() => setOpen(false)} className="text-slate-500 hover:text-slate-300">
                <X size={14} />
              </button>
            </div>
          </div>
          <div className="max-h-80 overflow-y-auto">
            {notifications.length === 0 ? (
              <p className="px-4 py-6 text-center text-sm text-slate-500">No notifications</p>
            ) : (
              notifications.map((n) => (
                <div key={n.id} className={`border-b border-slate-800 px-4 py-3 ${!n.is_read ? "bg-slate-800/30" : ""}`}>
                  <p className="text-sm font-medium text-slate-200">{n.title}</p>
                  <p className="mt-0.5 text-xs text-slate-400">{n.message}</p>
                  <p className="mt-1 text-[10px] text-slate-600">{new Date(n.created_at).toLocaleString()}</p>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
