import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import GithubLoginButton from "../components/GithubLoginButton.jsx";
import { getMe } from "../services/api.js";

export default function Login() {
  const navigate = useNavigate();
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    getMe()
      .then(() => navigate("/repos"))
      .catch(() => setChecking(false));
  }, [navigate]);

  if (checking) return <div className="center-screen">Loading…</div>;

  return (
    <div className="center-screen">
      <h1>ReadyIndex — AI Codebase Analyzer</h1>
      <p className="muted" style={{ maxWidth: 420, textAlign: "center" }}>
        Connect your GitHub account to get an AI-generated summary, code
        quality score, and bug report for any of your public repositories.
      </p>
      <GithubLoginButton />
    </div>
  );
}
