import { Check, Lock } from "lucide-react";

const STAGES = [
  { id: "matches", number: 1, label: "Potential Matches" },
  { id: "details", number: 2, label: "Match Details" },
  { id: "verify", number: 3, label: "Ownership Verification" },
  { id: "recovery", number: 4, label: "Recovery Confirmation" },
];

export function WorkflowStepper({
  activeStage,
  onSelectStage,
  hasSelectedMatch,
  isVerified,
  isRecovered,
}) {
  const activeIdx = STAGES.findIndex((s) => s.id === activeStage);

  return (
    <nav className="workflow-stepper" aria-label="Investigation workflow stages">
      {STAGES.map((stage, idx) => {
        const isUnlocked =
          stage.id === "matches" ||
          ((stage.id === "details" || stage.id === "verify") && hasSelectedMatch) ||
          (stage.id === "recovery" && hasSelectedMatch && isVerified);

        const isDone =
          idx < activeIdx ||
          (stage.id === "verify" && isVerified) ||
          (stage.id === "recovery" && isRecovered);

        const isActive = stage.id === activeStage;

        return (
          <button
            key={stage.id}
            type="button"
            disabled={!isUnlocked}
            className={`stepper-item ${isActive ? "active" : ""} ${isDone ? "done" : ""}`}
            onClick={() => isUnlocked && onSelectStage(stage.id)}
          >
            <span className="stepper-badge">
              {isDone && !isActive ? (
                <Check size={14} />
              ) : !isUnlocked && stage.id === "recovery" ? (
                <Lock size={13} />
              ) : (
                stage.number
              )}
            </span>
            <span className="stepper-text">
              <small>Step {stage.number}</small>
              <b>{stage.label}</b>
            </span>
          </button>
        );
      })}
    </nav>
  );
}
