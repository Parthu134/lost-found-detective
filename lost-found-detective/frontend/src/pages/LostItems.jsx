import { useState } from "react";
import {
  AlertCircle,
  Calendar,
  CheckCircle2,
  FolderSearch,
  Loader2,
  MapPin,
  RotateCw,
  ShieldCheck,
  Sparkles,
  Tag,
  X,
} from "lucide-react";
import { ItemCard } from "../components/items/ItemCard";
import { useDetective } from "../context/DetectiveContext";
import { formatDateTime } from "../utils/formatters";

export function LostItems() {
  const {
    myItems,
    openReportPage,
    lostMatchCheck,
    setLostMatchCheck,
    checkLostItemMatches,
    verifyStudentClaim,
    busy,
  } = useDetective();

  const [answers, setAnswers] = useState({});
  const [verifyFeedback, setVerifyFeedback] = useState({});

  const myLost = myItems.filter((x) => x.item_type === "lost");
  const activeLost = lostMatchCheck?.lostItem;
  const checkLoading = Boolean(lostMatchCheck?.loading);
  const checkError = lostMatchCheck?.error || "";
  const checkResult = lostMatchCheck?.result;
  const candidateMatches = checkResult?.matches || [];

  async function handleVerify(e, foundItemId) {
    e.preventDefault();
    const answer = (answers[foundItemId] || "").trim();
    if (!activeLost?.id || answer.length < 2) return;
    try {
      const res = await verifyStudentClaim({
        lostItemId: activeLost.id,
        foundItemId,
        answer,
      });
      setVerifyFeedback((prev) => ({ ...prev, [foundItemId]: res }));
    } catch {
      // handled cleanly in context error banner
    }
  }

  return (
    <section>
      <div className="panel-card section-banner">
        <div>
          <span className="eyebrow">MY LOST REPORTS</span>
          <h2>Lost Items</h2>
          <p>
            Click Check for Matches on any lost-item card to search across all campus found-item
            reports.
          </p>
        </div>
      </div>

      {activeLost && (
        <div className="panel-card" style={{ marginBottom: 18 }}>
          <div className="modal-head" style={{ marginBottom: 10 }}>
            <div>
              <span className="eyebrow">POTENTIAL MATCH SEARCH</span>
              <h3>Results for &ldquo;{activeLost.title}&rdquo;</h3>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <button
                type="button"
                className="secondary"
                disabled={checkLoading}
                onClick={() => checkLostItemMatches(activeLost)}
              >
                <RotateCw size={14} className={checkLoading ? "spin" : ""} /> Check Again
              </button>
              <button
                type="button"
                className="icon-btn"
                aria-label="Close match search results"
                onClick={() =>
                  setLostMatchCheck({ lostItem: null, loading: false, error: "", result: null })
                }
              >
                <X size={16} />
              </button>
            </div>
          </div>

          {checkLoading ? (
            <div className="empty compact">
              <Loader2 size={28} className="spin" />
              <b>Searching for potential matches...</b>
              <span>Comparing your report against active found items reported on campus.</span>
            </div>
          ) : checkError ? (
            <div className="alert error" style={{ marginBottom: 0 }}>
              <AlertCircle size={17} />
              <span style={{ flex: 1 }}>{checkError}</span>
              <button
                type="button"
                onClick={() => checkLostItemMatches(activeLost)}
                style={{ fontWeight: 700, textDecoration: "underline", marginLeft: 0 }}
              >
                Retry
              </button>
            </div>
          ) : checkResult && candidateMatches.length === 0 ? (
            <div className="empty compact">
              <Sparkles size={28} />
              <b>No Matches Found</b>
              <span>
                We couldn&apos;t find any matching found-item reports right now. We&apos;ll
                continue checking as new items are reported.
              </span>
              <button
                type="button"
                className="secondary"
                onClick={() => checkLostItemMatches(activeLost)}
              >
                <RotateCw size={14} /> Check Again
              </button>
            </div>
          ) : checkResult ? (
            <div className="auto-cand-list">
              {candidateMatches.map((m) => {
                const fItem = m.item;
                const confClass = (m.confidence_level || "low").toLowerCase();
                const vRes = verifyFeedback[fItem.id];
                return (
                  <div key={fItem.id} className="auto-cand-item">
                    <div className="auto-cand-banner">
                      <span className="review-badge further_review">
                        Potential Match — Ownership Verification Required
                      </span>
                      <span className={`confidence-badge ${confClass}`}>
                        {m.confidence_level || "Possible"} Confidence
                      </span>
                    </div>

                    <div className="auto-cand-body">
                      <img src={fItem.image_url} alt={fItem.title} className="auto-inv-thumb" />
                      <div style={{ flex: 1 }}>
                        <h4 style={{ margin: "0 0 4px" }}>{fItem.title}</h4>
                        <p className="detail-desc" style={{ margin: "0 0 8px" }}>
                          {fItem.description}
                        </p>
                        <div className="item-meta-pills">
                          <span>
                            <Tag size={11} /> {fItem.category}
                          </span>
                          <span>
                            <MapPin size={11} /> Found Location: {fItem.location}
                          </span>
                          <span>
                            <Calendar size={11} /> Reported: {formatDateTime(fItem.reported_at)}
                          </span>
                        </div>
                        <div className="match-summary-box" style={{ marginTop: 10, marginBottom: 0 }}>
                          <span className="eyebrow">WHY IT MAY MATCH</span>
                          <p>{m.human_explanation || (m.why_it_matches || []).join(" ")}</p>
                        </div>
                      </div>
                    </div>

                    <div className="verify-box" style={{ marginTop: 12 }}>
                      <div className="verify-head">
                        <ShieldCheck size={16} />
                        <strong>Demonstrate Ownership (Private Clue Check)</strong>
                      </div>
                      <p className="detail-desc" style={{ margin: "4px 0 8px" }}>
                        {m.challenge_prompt || m.disclaimer}
                      </p>
                      <form
                        onSubmit={(e) => handleVerify(e, fItem.id)}
                        style={{ display: "flex", gap: 8, flexWrap: "wrap" }}
                      >
                        <input
                          style={{ flex: 1, minWidth: 220 }}
                          value={answers[fItem.id] || ""}
                          onChange={(e) =>
                            setAnswers((prev) => ({ ...prev, [fItem.id]: e.target.value }))
                          }
                          placeholder="Describe unique marks, contents, or identifying details..."
                        />
                        <button
                          type="submit"
                          className="primary"
                          disabled={busy || (answers[fItem.id] || "").trim().length < 2}
                        >
                          Submit Ownership Check
                        </button>
                      </form>
                      {vRes && (
                        <div
                          className={`alert ${vRes.verified ? "success" : "warn"}`}
                          style={{ marginTop: 10, marginBottom: 0 }}
                        >
                          {vRes.verified ? <CheckCircle2 size={16} /> : <AlertCircle size={16} />}
                          <span>{vRes.message}</span>
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          ) : null}
        </div>
      )}

      {myLost.length === 0 ? (
        <div className="empty">
          <FolderSearch size={30} />
          <b>No lost item reports yet</b>
          <span>Use Report Lost Item in the sidebar if you misplaced something on campus.</span>
          <button className="primary" onClick={() => openReportPage("lost")}>
            Report Lost Item
          </button>
        </div>
      ) : (
        <div className="item-grid">
          {myLost.map((item) => (
            <ItemCard
              key={item.id}
              item={item}
              onInvestigate={() => checkLostItemMatches(item)}
            />
          ))}
        </div>
      )}
    </section>
  );
}
