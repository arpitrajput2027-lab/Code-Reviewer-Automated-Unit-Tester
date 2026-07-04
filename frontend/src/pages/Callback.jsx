import { useEffect } from "react";
import { useNavigate } from "react-router-dom";

// Safety-net landing page: the backend normally completes the OAuth exchange
// server-side and redirects straight to /repos with the session cookie set.
// This page just forwards along in case anything lands here directly.
export default function Callback() {
  const navigate = useNavigate();

  useEffect(() => {
    navigate("/repos", { replace: true });
  }, [navigate]);

  return <div className="center-screen">Signing you in…</div>;
}
