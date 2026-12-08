import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Mail, MessageSquare, Send, X } from "lucide-react";

export function NotificationComposerModal({
  pair,
  initialChannel = "email",
  initialTarget = "both",
  onPreview,
  onSend,
  onClose,
  busy,
}) {
  const [channel, setChannel] = useState(initialChannel);
  const [target, setTarget] = useState(initialTarget);
  const [preview, setPreview] = useState(null);
  const [previewErr, setPreviewErr] = useState("");
  const [subject, setSubject] = useState("");
  const [lostBody, setLostBody] = useState("");
  const [foundBody, setFoundBody] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [allowResend, setAllowResend] = useState(false);
  const [sendResult, setSendResult] = useState(null);

  useEffect(() => {
    let active = true;
    setPreviewErr("");
    setConfirmed(false);
    onPreview({
      lost_item_id: pair.lost_item.id,
      found_item_id: pair.found_item.id,
      channel,
      target,
    })
      .then((res) => {
        if (!active) return;
        setPreview(res);
        const lostR = res.recipients.find((r) => r.recipient_role === "lost_reporter");
        const foundR = res.recipients.find((r) => r.recipient_role === "found_reporter");
        setSubject(lostR?.subject || foundR?.subject || "");
        setLostBody(lostR?.message_preview || "");
        setFoundBody(foundR?.message_preview || "");
      })
      .catch((err) => {
        if (active) setPreviewErr(err.message || "Could not build notification preview.");
      });
    return () => {
      active = false;
    };
  }, [pair, channel, target, onPreview]);

  async function handleSend(e) {
    e.preventDefault();
    if (!confirmed) return;
    const res = await onSend({
      lost_item_id: pair.lost_item.id,
      found_item_id: pair.found_item.id,
      channel,
      target,
      confirm: true,
      allow_resend: allowResend,
      custom_subject: channel === "email" ? subject : null,
      custom_lost_message: lostBody,
      custom_found_message: foundBody,
    });
    setSendResult(res);
  }

  return (
    <div className="modal-backdrop">
      <div className="modal-card">
        <div className="modal-head">
          <div>
            <span className="eyebrow">INVESTIGATOR COMMUNICATION</span>
            <h3>Coordinate Notification</h3>
          </div>
          <button className="icon-btn" onClick={onClose} aria-label="Close modal">
            <X size={17} />
          </button>
        </div>

        <div className="modal-controls">
          <label>
            Channel
            <select value={channel} onChange={(e) => setChannel(e.target.value)}>
              <option value="email">Email</option>
              <option value="whatsapp">WhatsApp</option>
            </select>
          </label>
          <label>
            Recipients
            <select value={target} onChange={(e) => setTarget(e.target.value)}>
              <option value="both">Both Parties (Lost &amp; Found Reporters)</option>
              <option value="lost_reporter">Lost-Item Reporter Only</option>
              <option value="found_reporter">Found-Item Reporter Only</option>
            </select>
          </label>
        </div>

        {previewErr && (
          <div className="alert error">
            <AlertCircle size={16} /> <span>{previewErr}</span>
          </div>
        )}

        {preview && (
          <form onSubmit={handleSend} className="modal-form">
            {!preview.provider_configured && (
              <div className="alert warn">
                <AlertCircle size={16} />
                <span>
                  {channel === "email"
                    ? "Email provider (SMTP/Resend) is not configured in backend/.env—dispatch attempts will be logged as Failed."
                    : "WhatsApp provider (Meta Cloud API/Twilio) is not configured in backend/.env—dispatch attempts will be logged as Failed."}
                </span>
              </div>
            )}

            <div className="recipient-preview-list">
              {preview.recipients.map((r) => (
                <div
                  key={r.recipient_role}
                  className={`recipient-box ${r.eligible ? "ok" : "blocked"}`}
                >
                  <div className="recipient-top">
                    <b>
                      {r.recipient_role === "lost_reporter"
                        ? "Lost-Item Reporter"
                        : "Found-Item Reporter"}
                      : {r.name}
                    </b>
                    <span className={`badge-pill ${r.eligible ? "ok" : "fail"}`}>
                      {r.eligible ? "Eligible" : "Unavailable"}
                    </span>
                  </div>
                  <small>
                    {channel === "email" ? (
                      <>
                        <Mail size={12} /> {r.email || "No email provided"}
                      </>
                    ) : (
                      <>
                        <MessageSquare size={12} /> {r.phone_whatsapp || "No WhatsApp number"}
                      </>
                    )}
                    {" · "}Preferred: {r.preferred_channel} · Consent:{" "}
                    {r.contact_consent ? "Yes" : "No"}
                  </small>
                  {!r.eligible && (
                    <div className="unavail-note">
                      {r.unavailable_reason}
                      {r.alternative_channel && (
                        <button
                          type="button"
                          className="text-link-btn"
                          onClick={() => setChannel(r.alternative_channel)}
                        >
                          Switch to {r.alternative_channel}
                        </button>
                      )}
                    </div>
                  )}
                  {r.already_notified && (
                    <div className="dup-note">
                      Already notified via {channel} for this match.
                    </div>
                  )}
                </div>
              ))}
            </div>

            {preview.recipients.some((r) => r.already_notified) && (
              <label className="consent-inline">
                <input
                  type="checkbox"
                  checked={allowResend}
                  onChange={(e) => setAllowResend(e.target.checked)}
                />
                <span>Allow re-sending notification (duplicate override)</span>
              </label>
            )}

            {channel === "email" && (
              <label>
                Email Subject
                <input value={subject} onChange={(e) => setSubject(e.target.value)} />
              </label>
            )}

            {(target === "both" || target === "lost_reporter") && (
              <label>
                Message to Lost-Item Reporter
                <textarea
                  rows="5"
                  value={lostBody}
                  onChange={(e) => setLostBody(e.target.value)}
                />
              </label>
            )}

            {(target === "both" || target === "found_reporter") && (
              <label>
                Message to Found-Item Reporter
                <textarea
                  rows="5"
                  value={foundBody}
                  onChange={(e) => setFoundBody(e.target.value)}
                />
              </label>
            )}

            <label className="consent-inline confirm-check">
              <input
                type="checkbox"
                checked={confirmed}
                onChange={(e) => setConfirmed(e.target.checked)}
              />
              <span>
                I confirm sending this {channel} notification to the selected recipient(s).
              </span>
            </label>

            {sendResult && (
              <div className="send-results-box">
                {sendResult.results.map((r) => (
                  <div key={r.id} className={`send-row ${r.delivery_status}`}>
                    {r.delivery_status === "sent" || r.delivery_status === "delivered" ? (
                      <CheckCircle2 size={15} />
                    ) : (
                      <AlertCircle size={15} />
                    )}
                    <span>
                      <b>{r.recipient_role}</b> via {r.channel}:{" "}
                      <strong>{r.delivery_status.toUpperCase()}</strong>
                      {r.error_detail ? ` — ${r.error_detail}` : ""}
                    </span>
                  </div>
                ))}
              </div>
            )}

            <div className="modal-actions">
              <button type="button" className="secondary" onClick={onClose}>
                Close
              </button>
              <button className="primary" disabled={busy || !confirmed}>
                <Send size={14} /> {busy ? "Dispatching..." : "Confirm & Send"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
