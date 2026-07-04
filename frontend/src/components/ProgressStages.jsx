const STAGES = [
  { key: "pending", label: "Queued" },
  { key: "fetching", label: "Fetching" },
  { key: "chunking", label: "Chunking" },
  { key: "embedding", label: "Embedding" },
  { key: "analyzing", label: "Analyzing" },
  { key: "done", label: "Done" },
];

export default function ProgressStages({ status, progressPct }) {
  const currentIndex = STAGES.findIndex((s) => s.key === status);

  return (
    <div>
      <div className="stepper">
        {STAGES.map((s, idx) => {
          let cls = "step";
          if (status === "failed" && idx === currentIndex) cls += " failed";
          else if (idx < currentIndex || status === "done") cls += " done";
          else if (idx === currentIndex) cls += " active";
          return (
            <div key={s.key} className={cls}>
              {s.label}
            </div>
          );
        })}
      </div>
      <div className="progress-bar">
        <div className="progress-bar-fill" style={{ width: `${progressPct}%` }} />
      </div>
    </div>
  );
}
