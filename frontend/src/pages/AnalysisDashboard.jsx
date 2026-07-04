import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import ProgressStages from "../components/ProgressStages.jsx";
import ScoreGauge from "../components/ScoreGauge.jsx";
import SummaryCard from "../components/SummaryCard.jsx";
import BugList from "../components/BugList.jsx";
import { getJobResult, getJobStatus } from "../services/api.js";

const POLL_INTERVAL_MS = 2500;

export default function AnalysisDashboard() {
  const { jobId } = useParams();
  const navigate = useNavigate();
  const [statusData, setStatusData] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const pollRef = useRef(null);

  useEffect(() => {
    const poll = async () => {
      try {
        const data = await getJobStatus(jobId);
        setStatusData(data);

        if (data.status === "done") {
          clearInterval(pollRef.current);
          const res = await getJobResult(jobId);
          setResult(res);
        } else if (data.status === "failed") {
          clearInterval(pollRef.current);
          setError(data.error_message || "Analysis failed.");
        }
      } catch (e) {
        clearInterval(pollRef.current);
        setError(e?.response?.data?.detail || "Failed to fetch job status");
      }
    };

    poll();
    pollRef.current = setInterval(poll, POLL_INTERVAL_MS);
    return () => clearInterval(pollRef.current);
  }, [jobId]);

  return (
    <div className="container">
      <button className="btn secondary" onClick={() => navigate("/repos")} style={{ marginBottom: 20 }}>
        ← Back to repos
      </button>

      <h2>Analysis in Progress</h2>

      {statusData && (
        <ProgressStages status={statusData.status} progressPct={statusData.progress_pct} />
      )}
      {statusData && (
        <p className="muted">{statusData.current_stage}</p>
      )}

      {error && (
        <div className="card" style={{ borderColor: "var(--red)" }}>
          <strong style={{ color: "var(--red)" }}>Analysis failed</strong>
          <p>{error}</p>
        </div>
      )}

      {result && (
        <div style={{ display: "flex", flexDirection: "column", gap: 20, marginTop: 20 }}>
          <div style={{ display: "flex", gap: 20, flexWrap: "wrap" }}>
            <ScoreGauge score={result.score} />
            <div style={{ flex: 1, minWidth: 280 }}>
              <SummaryCard summary={result.summary} techStack={result.tech_stack} />
            </div>
          </div>
          <BugList bugs={result.bugs} />
          <Link className="btn" to={`/chat/${jobId}`}>💬 Chat with this repo</Link>
        </div>
      )}
    </div>
  );
}
