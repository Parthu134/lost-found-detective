import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  HelpCircle,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { useInvestigation } from "../hooks/useInvestigation";

const STATE_LABELS = {
  verified: "Ownership Verified",
  inconclusive: "More Details Needed",
  failed: "Details Did Not Match",
};

export function OwnershipVerification() {
  const {
    busy,
    selectedLost,
    selectedMatch,
    answer,
    setAnswer,
    verification,
    submitVerification,
    setInvestigationStage,
  } = useInvestigation();

  if (!selectedLost || !selectedMatch) return null;

  function handleSubmit(e) {
    e.preventDefault();
    submitVerification();
  }

  return (
    <section className="narrow-page">
      <div className="step-nav">
        <button
          className="secondary"
          onClick={() => setInvestigationStage("details")}
        >
          <ArrowLeft size={14} /> Back to Match Details
        </button>
      </div>

      <div className="panel-card">
        <div className="verify-header">
          <div className="float-icon">
            <ShieldCheck size={22} />
          </div>
          <div>
            <span className="eyebrow">STAGE 3 · OWNERSHIP VERIFICATION</span>
            <h2>Verify Ownership Details</h2>
            <p>
              To protect everyone's belongings, the finder recorded one private detail. Answer below
              to confirm this item belongs to you.
            </p>
          </div>
        </div>

        <div className="challenge-box">
          <b>
            <HelpCircle size={15} /> Security Question
          </b>
          <p>
            {selectedMatch.challenge_prompt ||
              "Describe the private identifying detail recorded by the finder."}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="report-form">
          <label>
            Your Answer
            <input
              required
              minLength={2}
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Describe the sticker, engraving, wallpaper, or hidden detail..."
            />
          </label>
          <button className="primary full" disabled={busy || !answer.trim()}>
            {busy ? "Checking Your Answer..." : "Verify Ownership"}
            <ArrowRight size={15} />
          </button>
        </form>

        {verification && (
          <div className={`verify-banner ${verification.state}`}>
            <div className="verify-banner-head">
              {verification.state === "verified" ? (
                <CheckCircle2 size={20} />
              ) : verification.state === "inconclusive" ? (
                <HelpCircle size={20} />
              ) : (
                <AlertCircle size={20} />
              )}
              <div>
                <b>{STATE_LABELS[verification.state] || "Verification Result"}</b>
                <p>{verification.message}</p>
              </div>
            </div>

            {verification.requires_supervised_handover && (
              <div className="handover-warning">
                <ShieldAlert size={16} />
                <span>{verification.handover_protocol}</span>
              </div>
            )}

            {verification.verified && (
              <button
                className="recover-btn"
                onClick={() => setInvestigationStage("recovery")}
              >
                Proceed to Recovery Confirmation <ArrowRight size={16} />
              </button>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
