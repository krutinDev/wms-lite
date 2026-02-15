const API_BASE_URL = "http://localhost:8000/api";

function getToken() {
  return localStorage.getItem("token");
}

async function apiRequest(path, { method = "GET", body = null, auth = true } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (auth) {
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : null,
  });

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    // Унифицированная ошибка API
    const msg = data?.error?.message || `HTTP ${res.status}`;
    const code = data?.error?.code || "HTTP_ERROR";
    throw new Error(`${code}: ${msg}`);
  }

  return data;
}
