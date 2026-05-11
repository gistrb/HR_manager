const DJANGO_URL = import.meta.env.VITE_DJANGO_URL || "http://localhost:8000";

async function request(path, { method = "GET", body, employeeCode } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (employeeCode) {
    headers["X-Employee-Code"] = employeeCode;
  }

  const res = await fetch(`${DJANGO_URL}/api/public/${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: `HTTP ${res.status}` }));
    throw new Error(err.error || err.detail || `HTTP ${res.status}`);
  }

  return res.json();
}

export function api(employeeCode) {
  return {
    get: (path) => request(path, { employeeCode }),
    post: (path, body) => request(path, { method: "POST", body, employeeCode }),
    put: (path, body) => request(path, { method: "PUT", body, employeeCode }),
    delete: (path) => request(path, { method: "DELETE", employeeCode }),
  };
}
