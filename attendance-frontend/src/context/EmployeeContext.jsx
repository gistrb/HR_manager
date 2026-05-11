import { createContext, useContext, useState, useEffect, useCallback } from "react";
import { whoami } from "../services/api";

const EmployeeContext = createContext();

export function EmployeeProvider({ children }) {
  const [employeeCode, setEmployeeCode] = useState(localStorage.getItem("hr_employee_code") || "");
  const [employee, setEmployee] = useState(null);
  const [loading, setLoading] = useState(false);

  const fetchEmployee = useCallback(async (code) => {
    if (!code) {
      setEmployee(null);
      return;
    }
    setLoading(true);
    try {
      const data = await whoami(code);
      setEmployee(data);
    } catch {
      setEmployee(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (employeeCode) {
      fetchEmployee(employeeCode);
    } else {
      setEmployee(null);
    }
  }, [employeeCode, fetchEmployee]);

  const setCode = (code) => {
    setEmployeeCode(code);
    localStorage.setItem("hr_employee_code", code);
  };

  const setEmployeeDirect = (emp) => {
    setEmployee(emp);
    setEmployeeCode(emp.employee_code);
    localStorage.setItem("hr_employee_code", emp.employee_code);
  };

  const logout = () => {
    setEmployeeCode("");
    setEmployee(null);
    localStorage.removeItem("hr_employee_code");
  };

  return (
    <EmployeeContext.Provider value={{ employeeCode, employee, setCode, setEmployeeDirect, logout, loading, refresh: () => fetchEmployee(employeeCode) }}>
      {children}
    </EmployeeContext.Provider>
  );
}

export function useEmployee() {
  return useContext(EmployeeContext);
}
