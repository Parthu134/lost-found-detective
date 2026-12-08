import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  PackageCheck,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { useInvestigation } from "../hooks/useInvestigation";
import { formatDateTime } from "../utils/formatters";

export function RecoveryConfirmation() {
  const {
    busy,
    selectedLost,
    selectedMatch,
    verification,
    recoveryReceipt,
    confirmRecovery,
    setInvestigationStage,
    returnToDashboardFromWorkflow,
  } = useInvestigation();

  if (!selectedMatch || !verification?.verified) return null;

  return (
    <section className="narrow-page">
      <div className="step-nav">
        <button
          className="secondary"
          onClick={() => setInvestigationStage("verify")}
        >
          <ArrowLeft size={14} /> Back to Ownership Verification
        </button>
      </div>

      <div className="panel-card">
        <span className="eyebrow">STAGE 4 · RECOVERY CONFIRMATION</span>
        <h2>
          {recoveryReceipt ? "Item Recovery Confirmed" : "Confirm Item Recovery"}
        </h2>

        {!recoveryReceipt ? (
          <>
            <p className="detail-desc">
              Confirming recovery marks the found item{" "}
              <strong>{selectedMatch.item.title}</strong>
              {selectedLost ? (
                <>
                  {" "}
                  and your lost report <strong>{selectedLost.title}</strong>
                </>
              ) : null}{" "}
              as recovered.
            </p>

            {verification?.requires_supervised_handover && (
              <div className="handover-warning">
                <ShieldAlert size={17} />
                <span>{verification.handover_protocol}</span>
              </div>
            )}

            <div className="checklist">
              <div>
                <ClipboardCheck size={16} /> Ownership verification completed
              </div>
              <div>
                <ShieldCheck size={16} /> Campus supervised handover policy reviewed
              </div>
              <div>
                <PackageCheck size={16} /> Ready to mark item as recovered
              </div>
            </div>

            <button
              className="recover-btn"
              disabled={busy}
              onClick={confirmRecovery}
            >
              {busy ? "Updating Status..." : "Confirm & Mark Recovered"}
              <CheckCircle2 size={16} />
            </button>
          </>
        ) : (
          <div className="receipt-box">
            <div className="receipt-badge">
              <CheckCircle2 size={24} />
              <div>
                <b>Status Updated: RECOVERED</b>
                <small>Confirmed at {formatDateTime(recoveryReceipt.recovered_at)}</small>
              </div>
            </div>
            <p>{recoveryReceipt.handover_guidance}</p>
            <div className="receipt-items">
              <div>
                <span>Found Item</span>
                <b>{recoveryReceipt.item?.title}</b>
                <small>Status: {recoveryReceipt.item?.status}</small>
              </div>
              {recoveryReceipt.lost_item && (
                <div>
                  <span>Lost Report</span>
                  <b>{recoveryReceipt.lost_item.title}</b>
                  <small>Status: {recoveryReceipt.lost_item.status}</small>
                </div>
              )}
            </div>
            <button
              className="primary full"
              onClick={returnToDashboardFromWorkflow}
            >
              Return to Dashboard <ArrowRight size={15} />
            </button>
          </div>
        )}
      </div>
    </section>
  );
}
