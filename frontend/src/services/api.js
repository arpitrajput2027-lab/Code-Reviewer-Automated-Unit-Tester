import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: BASE_URL,
  withCredentials: true, // send httpOnly session cookie
});

export const getMe = () => api.get("/auth/github/me").then((r) => r.data);
export const logout = () => api.post("/auth/github/logout");
export const githubLoginUrl = () => `${BASE_URL}/auth/github/login`;

export const listRepos = () => api.get("/repos").then((r) => r.data);

export const startAnalysis = (repoFullName) =>
  api.post("/analysis/start", { repo_full_name: repoFullName }).then((r) => r.data);

export const getJobStatus = (jobId) =>
  api.get(`/analysis/status/${jobId}`).then((r) => r.data);

export const getJobResult = (jobId) =>
  api.get(`/analysis/result/${jobId}`).then((r) => r.data);

export const askQuestion = (jobId, question) =>
  api.post("/analysis/ask", { job_id: jobId, question }).then((r) => r.data);

export default api;
