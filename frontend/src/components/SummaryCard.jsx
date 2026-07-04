export default function SummaryCard({ summary, techStack }) {
  return (
    <div className="card">
      <h3 style={{ marginTop: 0 }}>Project Summary</h3>
      <p style={{ lineHeight: 1.6 }}>{summary || "No summary available."}</p>
      {techStack?.length > 0 && (
        <>
          <h4 style={{ marginBottom: 8 }}>Detected Tech Stack</h4>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {techStack.map((t) => (
              <span key={t} className="badge low" style={{ textTransform: "none" }}>
                {t}
              </span>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
