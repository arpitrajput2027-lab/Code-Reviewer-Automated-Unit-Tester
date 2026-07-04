export default function RepoCard({ repo, onAnalyze, analyzing }) {
  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "start" }}>
        <div>
          <h3 style={{ margin: "0 0 6px 0" }}>{repo.full_name}</h3>
          <p className="muted" style={{ margin: "0 0 10px 0", fontSize: 14 }}>
            {repo.description || "No description"}
          </p>
        </div>
      </div>
      <div style={{ display: "flex", gap: 12, fontSize: 13, color: "var(--muted)", marginBottom: 14 }}>
        {repo.language && <span>🔤 {repo.language}</span>}
        <span>⭐ {repo.stargazers_count}</span>
      </div>
      <button className="btn" disabled={analyzing} onClick={() => onAnalyze(repo.full_name)}>
        {analyzing ? "Starting…" : "Analyze"}
      </button>
    </div>
  );
}
