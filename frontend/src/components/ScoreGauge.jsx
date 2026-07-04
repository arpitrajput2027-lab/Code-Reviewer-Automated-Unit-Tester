export default function ScoreGauge({ score }) {
  const pct = Math.max(0, Math.min(100, score ?? 0));
  const color = pct >= 80 ? "var(--green)" : pct >= 60 ? "var(--yellow)" : pct >= 40 ? "var(--orange)" : "var(--red)";

  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (pct / 100) * circumference;

  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
      <svg width="140" height="140" viewBox="0 0 140 140">
        <circle cx="70" cy="70" r={radius} stroke="var(--border)" strokeWidth="12" fill="none" />
        <circle
          cx="70" cy="70" r={radius}
          stroke={color}
          strokeWidth="12"
          fill="none"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          transform="rotate(-90 70 70)"
        />
        <text x="70" y="78" textAnchor="middle" fontSize="28" fontWeight="700" fill="var(--text)">
          {pct}
        </text>
      </svg>
      <span className="muted">Code Quality Score</span>
    </div>
  );
}
