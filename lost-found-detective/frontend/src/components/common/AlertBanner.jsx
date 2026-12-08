import { AlertCircle, CheckCircle2, RotateCw, ShieldAlert, X } from "lucide-react";

export function AlertBanner({ variant = "error", message, onDismiss, onRetry }) {
  if (!message) return null;

  const Icon =
    variant === "success"
      ? CheckCircle2
      : variant === "warn"
      ? ShieldAlert
      : AlertCircle;

  return (
    <div className={`alert ${variant}`}>
      <Icon size={17} />
      <span style={{ flex: 1 }}>{message}</span>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          style={{
            marginLeft: 0,
            display: "inline-flex",
            alignItems: "center",
            gap: 4,
            fontWeight: 600,
            textDecoration: "underline",
          }}
        >
          <RotateCw size={13} /> Retry
        </button>
      )}
      {onDismiss && (
        <button type="button" onClick={onDismiss} aria-label="Dismiss message" style={{ marginLeft: 0 }}>
          <X size={15} />
        </button>
      )}
    </div>
  );
}
