import { useState, useMemo } from "react";

export default function BugList({ bugs }) {
  const [expandedFiles, setExpandedFiles] = useState({});

  const grouped = useMemo(() => {
    const g = {};
    for (const bug of bugs) {
      if (!g[bug.file]) g[bug.file] = [];
      g[bug.file].push(bug);
    }
    return g;
  }, [bugs]);

  const toggle = (file) => setExpandedFiles((prev) => ({ ...prev, [file]: !prev[file] }));

  if (bugs.length === 0) {
    return (
      <div className="card">
        <h3 style={{ marginTop: 0 }}>Issues Found</h3>
        <p className="muted">No issues detected. 🎉</p>
      </div>
    );
  }

  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Issues Found ({bugs.length})</h3>
      {Object.entries(grouped).map(([file, fileBugs]) => (
        <div key={file} style={{ marginBottom: 10, borderBottom: "1px solid var(--border)", paddingBottom: 10 }}>
          <div
            onClick={() => toggle(file)}
            style={{ cursor: "pointer", display: "flex", justifyContent: "space-between", fontWeight: 600 }}
          >
            <span>{file}</span>
            <span className="muted">{fileBugs.length} issue(s) {expandedFiles[file] ? "▲" : "▼"}</span>
          </div>
          {expandedFiles[file] && (
            <div style={{ marginTop: 10, display: "flex", flexDirection: "column", gap: 10 }}>
              {fileBugs.map((bug, idx) => (
                <div key={idx} style={{ paddingLeft: 8, borderLeft: "2px solid var(--border)" }}>
                  <div style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 4 }}>
                    <span className={`badge ${bug.severity}`}>{bug.severity}</span>
                    <span className="muted" style={{ fontSize: 13 }}>lines {bug.line_range}</span>
                  </div>
                  <p style={{ margin: "4px 0" }}>{bug.issue}</p>
                  <p className="muted" style={{ margin: 0, fontSize: 13 }}>💡 {bug.suggestion}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
