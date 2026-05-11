import { useState, useEffect } from "react";
import { useEmployee } from "../context/EmployeeContext";
import { api } from "../services/django";
import { ChevronDown, ChevronRight, User, Users, Building2 } from "lucide-react";

function buildTree(employees) {
  const map = {};
  const roots = [];

  employees.forEach((emp) => {
    map[emp.employee_code] = { ...emp, children: [] };
  });

  employees.forEach((emp) => {
    if (emp.manager_code && map[emp.manager_code]) {
      map[emp.manager_code].children.push(map[emp.employee_code]);
    } else if (!emp.manager_code) {
      roots.push(map[emp.employee_code]);
    }
  });

  return roots;
}

function OrgNode({ node, depth = 0 }) {
  const [expanded, setExpanded] = useState(depth < 2);
  const hasChildren = node.children?.length > 0;

  const roleColors = {
    admin: "border-purple-500 bg-purple-500/5",
    manager: "border-blue-500 bg-blue-500/5",
    employee: "border-slate-600 bg-slate-800/50",
  };

  const roleIcons = {
    admin: "👑",
    manager: "👔",
    employee: "👤",
  };

  return (
    <div className="select-none">
      <div
        className={`inline-flex items-center gap-3 rounded-lg border px-4 py-3 ${roleColors[node.role] || roleColors.employee} mb-1 cursor-pointer hover:brightness-110 transition`}
        onClick={() => hasChildren && setExpanded(!expanded)}
      >
        {hasChildren ? (
          expanded ? <ChevronDown size={14} className="text-slate-400" /> : <ChevronRight size={14} className="text-slate-400" />
        ) : (
          <span className="w-3.5" />
        )}
        <span className="text-lg">{roleIcons[node.role] || "👤"}</span>
        <div>
          <p className="text-sm font-medium text-slate-200">{node.first_name} {node.last_name}</p>
          <p className="text-[10px] text-slate-500">{node.designation} — {node.department}</p>
        </div>
        {hasChildren && (
          <span className="ml-2 rounded-full bg-slate-700 px-2 py-0.5 text-[10px] text-slate-400">
            {node.children.length}
          </span>
        )}
      </div>

      {expanded && hasChildren && (
        <div className="ml-8 border-l-2 border-slate-700 pl-6 pt-1 space-y-1">
          {node.children.map((child) => (
            <OrgNode key={child.employee_code} node={child} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
}

export default function OrgChart() {
  const { employee } = useEmployee();
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [tree, setTree] = useState([]);

  useEffect(() => {
    if (!employee) return;
    setLoading(true);
    api(employee.employee_code)
      .get("employees/")
      .then((data) => {
        setEmployees(data);
        setTree(buildTree(data));
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [employee]);

  if (loading) return <div className="p-8 text-slate-400">Loading org chart...</div>;

  const depts = [...new Set(employees.map((e) => e.department))];

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-100">Organization Chart</h2>
        <div className="text-xs text-slate-500">
          {employees.length} employees · {depts.length} departments
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {depts.map((dept) => {
          const deptEmployees = employees.filter((e) => e.department === dept);
          const deptTree = buildTree(deptEmployees);
          const manager = deptEmployees.find((e) => e.role === "manager");

          return (
            <div key={dept} className="rounded-xl border border-slate-700 bg-slate-900 p-5">
              <div className="flex items-center gap-2 mb-4">
                <Building2 size={16} className="text-indigo-400" />
                <h3 className="text-sm font-semibold text-slate-200">{dept}</h3>
                <span className="text-xs text-slate-500">({deptEmployees.length})</span>
              </div>
              {deptTree.length > 0 ? (
                deptTree.map((node) => <OrgNode key={node.employee_code} node={node} />)
              ) : (
                <p className="text-xs text-slate-600">No manager assigned</p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
