import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import RepoCard from "../components/RepoCard.jsx";
import { getMe, listRepos, logout, startAnalysis } from "../services/api.js";

export default function RepoPicker() {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [repos, setRepos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [analyzingRepo, setAnalyzingRepo] = useState(null);

  useEffect(() => {
    getMe()
      .then((u) => {
        setUser(u);
        return listRepos();
      })
      .then((r) => setRepos(r))
      .catch(() => navigate("/"))
      .finally(() => setLoading(false));
  }, [navigate]);

  const handleAnalyze = async (fullName) => {
    setAnalyzingRepo(fullName);
    setError(null);
    try {
      const { job_id } = await startAnalysis(fullName);
      navigate(`/analysis/${job_id}`);
    } catch (e) {
      setError(e?.response?.data?.detail || "Failed to start analysis");
      setAnalyzingRepo(null);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/");
  };

  if (loading) return <div className="center-screen">Loading your repositories…</div>;

  return (
    <div>
      <div className="topbar">
        <strong>ReadyIndex</strong>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          {user?.avatar_url && (
            <img src={user.avatar_url} alt="" width={28} height={28} style={{ borderRadius: "50%" }} />
          )}
          <span>{user?.username}</span>
          <button className="btn secondary" onClick={handleLogout}>Log out</button>
        </div>
      </div>

      <div className="container">
        <h2>Your Public Repositories</h2>
        {error && <p style={{ color: "var(--red)" }}>{error}</p>}
        {repos.length === 0 ? (
          <p className="muted">No public repositories found on your GitHub account.</p>
        ) : (
          <div className="grid">
            {repos.map((repo) => (
              <RepoCard
                key={repo.full_name}
                repo={repo}
                analyzing={analyzingRepo === repo.full_name}
                onAnalyze={handleAnalyze}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
