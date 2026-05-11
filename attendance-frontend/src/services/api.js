const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8001";

export async function sendMessageToAgent(message, employeeCode = null) {
  const payload = { message };
  if (employeeCode) {
    payload.employee_code = employeeCode;
  }

  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = await res.json();
  return data.reply;
}

export async function streamMessageToAgent(message, employeeCode, onStatus, onToken, onDone) {
  const payload = { message };
  if (employeeCode) {
    payload.employee_code = employeeCode;
  }

  const res = await fetch(`${API_BASE}/api/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) throw new Error(`HTTP ${res.status}`);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      if (line.startsWith("data: ")) {
        try {
          const data = JSON.parse(line.slice(6));
          if (data.type === "status") {
            onStatus(data.message);
          } else if (data.type === "token") {
            onToken(data.content);
          } else if (data.type === "done") {
            onDone();
          }
        } catch {
          // skip malformed lines
        }
      }
    }
  }
}

export async function whoami(employeeCode) {
  const res = await fetch(`${API_BASE}/api/whoami/${employeeCode}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
