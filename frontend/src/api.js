const BASE_URL = (import.meta.env.VITE_API_URL || "https://leetcomp-dytd.onrender.com").replace(/\/$/, "");

const req = async (path, opts = {}) => {
  const r = await fetch(`${BASE_URL}${path}`, {
    credentials: "include",
    ...opts,
  });
  if (!r.ok) {
    const err = new Error(`API error ${r.status}`);
    err.status = r.status;
    throw err;
  } 
  return r.json();
};

export const fetchCompanies = () => req("/companies");

export const fetchProblems = (company) =>
  req(`/problems?company=${encodeURIComponent(company)}`);

export const fetchAttempts = () => req("/attempts");

export const saveAttempt = (problem_id, status) =>
  req("/attempts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ problem_id, status }),
  });

export const fetchStats = () => req("/stats");

export const login = (email, password) =>
  req("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

export const signup = (email, password) =>
  req("/api/auth/signup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

export const logout = () => req("/api/auth/logout", { method: "POST" });
