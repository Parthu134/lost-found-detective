export function AgentTraceGrid({ trace }) {
  if (!trace || trace.length === 0) return null;

  return (
    <div className="trace-grid">
      {trace.map((step) => (
        <div className="trace-card" key={step.agent}>
          <div className="trace-top">
            <b>{step.agent}</b>
            <span className="badge-ok">{step.status}</span>
          </div>
          <p>{step.summary}</p>
        </div>
      ))}
    </div>
  );
}
