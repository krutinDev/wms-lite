function saveAuth(token, user) {
  localStorage.setItem("token", token);
  localStorage.setItem("user", JSON.stringify(user));
}

function clearAuth() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
}

function getUser() {
  const raw = localStorage.getItem("user");
  return raw ? JSON.parse(raw) : null;
}

function requireAuth() {
  const token = localStorage.getItem("token");
  if (!token) {
    window.location.href = "login.html";
  }
}

async function login(email, password) {
  const form = new URLSearchParams();
  form.set("username", email);
  form.set("password", password);

  const res = await fetch(`${API_BASE_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: form,
  });

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const msg = data?.error?.message || "Ошибка входа";
    throw new Error(msg);
  }

  const token = data.data.token.access_token;
  const user = data.data.user;
  saveAuth(token, user);
  return user;
}

async function register(email, password, full_name) {
  const data = await apiRequest("/auth/register", {
    method: "POST",
    auth: false,
    body: { email, password, full_name },
  });
  const token = data.data.token.access_token;
  const user = data.data.user;
  saveAuth(token, user);
  return user;
}

function logout() {
  clearAuth();
  window.location.href = "login.html";
}
