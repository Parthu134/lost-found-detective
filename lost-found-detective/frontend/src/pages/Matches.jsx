import { useEffect, useMemo } from "react";
import {
  ArrowLeft,
  CheckCircle2,
  Clock3,
  Loader2,
  MapPin,
  Search,
  Sparkles,
} from "lucide-react";
import { CandidateCard } from "../components/matches/CandidateCard";
import { WorkflowStepper } from "../components/matches/WorkflowStepper";
import { useDetective } from "../context/DetectiveContext";
import { useInvestigation } from "../hooks/useInvestigation";
import { useItems } from "../hooks/useItems";
import { formatDateTime } from "../utils/formatters";
import { MatchExplanation } from "./MatchExplanation";
import { OwnershipVerification } from "./OwnershipVerification";
import { RecoveryConfirmation } from "./RecoveryConfirmation";

export function Matches() {
  const { myItems, studentToken } = useDetective();
  const { lostItems, openLostItems } = useItems();
  const {
    busy,
    searchingMatches,
    investigationStage,
    setInvestigationStage,
    selectedLost,
    investigation,
    selectedMatch,
    verification,
    recoveryReceipt,
    runInvestigation,
    openMatchExplanation,
    setPage,
  } = useInvestigation();

  // If student is signed in, scope dropdown to their own lost items when available
  const availableLostItems = useMemo(() => {
    const myLost = myItems.filter((x) => x.item_type === "lost");
    return studentToken && myLost.length > 0 ? myLost : lostItems;
  }, [myItems, studentToken, lostItems]);

  useEffect(() => {
    if (!selectedLost && !searchingMatches && availableLostItems.length > 0) {
      const target =
        availableLostItems.find((x) => x.status !== "recovered") ||
        openLostItems[0] ||
        availableLostItems[0];
      if (target) {
        runInvestigation(target);
      }
    }
  }, [selectedLost, searchingMatches, availableLostItems, openLostItems, runInvestigation]);

  const matches = investigation?.matches || [];
  const hasMatches = matches.length > 0;
  const activeStage =
    investigationStage === "recovery" && !verification?.verified
      ? "verify"
      : investigationStage;

  return (
    <section>
      <WorkflowStepper
        activeStage={activeStage}
        onSelectStage={setInvestigationStage}
        hasSelectedMatch={Boolean(selectedMatch)}
        isVerified={Boolean(verification?.verified)}
        isRecovered={Boolean(recoveryReceipt)}
      />

      {activeStage === "matches" && (
        <>
          <div className="panel-card selector-bar">
            <div>
              <span className="eyebrow">YOUR LOST REPORT</span>
              <h3>Choose a Lost Item to Check</h3>
            </div>
            <div className="selector-controls">
              <select
                value={selectedLost?.id || ""}
                onChange={(e) => {
                  const chosen = availableLostItems.find((x) => x.id === e.target.value);
                  if (chosen) runInvestigation(chosen);
                }}
                disabled={availableLostItems.length === 0}
              >
                <option value="" disabled>
                  {availableLostItems.length === 0
                    ? "No lost reports submitted yet"
                    : "Select a lost item..."}
                </option>
                {availableLostItems.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.title} ({l.location})
                  </option>
                ))}
              </select>
              <button
                className="secondary"
                disabled={!selectedLost || busy}
                onClick={() => runInvestigation(selectedLost)}
              >
                Check Again
              </button>
            </div>
          </div>

          {!selectedLost ? (
            <div className="empty">
              <Sparkles size={30} />
              <b>No lost item reports yet</b>
              <span>
                Submit a report using Report Lost Item in the left sidebar to start searching for
                potential matches.
              </span>
              <button className="primary" onClick={() => setPage("dashboard")}>
                Back to Dashboard
              </button>
            </div>
          ) : (
            <>
              <div className="investigation-head">
                <div className="target-summary">
                  <img
                    src={selectedLost.image_url}
                    alt={selectedLost.title}
                    className="thumb-lg"
                  />
                  <div>
                    <span className="eyebrow">LOST ITEM · {selectedLost.category}</span>
                    <h2>{selectedLost.title}</h2>
                    <p>{selectedLost.description}</p>
                    <div className="inline-meta">
                      <span>
                        <MapPin size={13} /> {selectedLost.location}
                      </span>
                      <span>
                        <Clock3 size={13} /> {formatDateTime(selectedLost.reported_at)}
                      </span>
                    </div>
                  </div>
                </div>
                <button className="secondary" onClick={() => setPage("dashboard")}>
                  <ArrowLeft size={14} /> Dashboard
                </button>
              </div>

              <div className="panel-card">
                <div className="section-head">
                  <div>
                    <span className="eyebrow">STAGE 1 · POTENTIAL MATCHES</span>
                    <h2>Potential Matches</h2>
                  </div>
                  {!searchingMatches && investigation && (
                    <span className="status-chip ok">
                      <CheckCircle2 size={14} /> Investigation completed
                    </span>
                  )}
                </div>

                {searchingMatches ? (
                  <div className="student-status-banner searching">
                    <Loader2 size={20} className="spin" />
                    <div>
                      <b>Searching for matches...</b>
                      <p>Comparing your report with recently found items across campus.</p>
                    </div>
                  </div>
                ) : hasMatches ? (
                  <>
                    <div className="student-status-banner found">
                      <Sparkles size={20} />
                      <div>
                        <b>Possible matches found</b>
                        <p>
                          {investigation?.headline ||
                            `Good news! We found ${matches.length} item(s) that might match your lost item.`}
                        </p>
                      </div>
                    </div>

                    <div className="candidate-grid">
                      {matches.map((m) => (
                        <CandidateCard
                          key={m.item.id}
                          candidate={m}
                          onInspect={openMatchExplanation}
                        />
                      ))}
                    </div>

                    <p className="student-footnote">
                      {investigation?.disclaimer ||
                        "This is an AI-generated potential match. It does not confirm ownership. Please complete ownership verification before collecting the item."}
                    </p>
                  </>
                ) : (
                  <div className="student-status-banner none">
                    <Search size={20} />
                    <div>
                      <b>No matching items found</b>
                      <p>
                        {investigation?.headline ||
                          "No matching found items have been logged yet. Check back soon as new items are reported."}
                      </p>
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </>
      )}

      {activeStage === "details" && <MatchExplanation />}
      {activeStage === "verify" && <OwnershipVerification />}
      {activeStage === "recovery" && <RecoveryConfirmation />}
    </section>
  );
}
