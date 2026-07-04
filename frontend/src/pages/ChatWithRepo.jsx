import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { askQuestion } from "../services/api.js";

export default function ChatWithRepo() {
  const { jobId } = useParams();
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;

    const userMsg = { role: "user", content: question };
    setMessages((prev) => [...prev, userMsg]);
    setQuestion("");
    setLoading(true);

    try {
      const { answer, sources } = await askQuestion(jobId, userMsg.content);
      const sourcesText = sources?.length ? `\n\nSources: ${sources.join(", ")}` : "";
      setMessages((prev) => [...prev, { role: "assistant", content: answer + sourcesText }]);
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: e?.response?.data?.detail || "Something went wrong." },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <button className="btn secondary" onClick={() => navigate(`/analysis/${jobId}`)} style={{ marginBottom: 20 }}>
        ← Back to results
      </button>

      <h2>Chat with this repository</h2>
      <div className="card">
        <div className="chat-box">
          {messages.length === 0 && (
            <p className="muted">Ask anything about how this codebase works.</p>
          )}
          {messages.map((m, idx) => (
            <div key={idx} className={`chat-msg ${m.role}`} style={{ whiteSpace: "pre-wrap" }}>
              {m.content}
            </div>
          ))}
          {loading && <div className="chat-msg assistant muted">Thinking…</div>}
        </div>
        <form onSubmit={handleAsk} style={{ display: "flex", gap: 10, marginTop: 12 }}>
          <input
            type="text"
            placeholder="e.g. Where is authentication handled?"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button className="btn" type="submit" disabled={loading}>Send</button>
        </form>
      </div>
    </div>
  );
}
