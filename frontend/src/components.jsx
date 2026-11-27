// Small shared UI pieces.

export function DecisionBadge({ decision }) {
  return <span className={`badge badge-${decision === "PASS" ? "pass" : "reject"}`}>{decision}</span>;
}

export function SeverityBadge({ severity }) {
  return <span className={`badge badge-sev-${severity?.toLowerCase()}`}>{severity}</span>;
}

export function Stat({ label, value, hint, tone }) {
  return (
    <div className={`stat ${tone ? `stat-${tone}` : ""}`}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}</span>
      {hint && <span className="stat-hint">{hint}</span>}
    </div>
  );
}

export function PageHeader({ title, subtitle, children }) {
  return (
    <header className="page-header">
      <div>
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {children && <div className="page-actions">{children}</div>}
    </header>
  );
}

export function ErrorBox({ message }) {
  return message ? <div className="error-box">{message}</div> : null;
}
