import { ArrowRight, CheckCircle2, UploadCloud } from "lucide-react";
import { CATEGORIES } from "../../config/env";

export function ReportForm({
  type,
  form,
  setForm,
  preview,
  onFileChange,
  onSubmit,
  busy,
  lastSubmittedItem,
  onInvestigate,
  onBack,
}) {
  const isFound = type === "found";
  const update = (k, v) => setForm((f) => ({ ...f, [k]: v }));

  async function handleFormSubmit(e) {
    e.preventDefault();
    const ok = await onSubmit();
    if (ok) {
      e.target.reset();
    }
  }

  return (
    <section className="form-panel">
      <div className="form-intro">
        <span className="eyebrow">
          {isFound ? "FOUND ITEM SUBMISSION" : "LOST ITEM SUBMISSION"}
        </span>
        <h2>{isFound ? "Log an item you found." : "Report a missing belonging."}</h2>
        <p>
          {isFound
            ? "Upload a clear photo and record one private detail that only the real owner would know."
            : "Share accurate details and a photo so Findly can help look for matching found items on campus."}
        </p>
      </div>

      {lastSubmittedItem && (
        <div className="vision-result-box">
          <div className="vision-head">
            <CheckCircle2 size={18} />
            <b>
              {lastSubmittedItem.item_type === "lost"
                ? "Your lost item report is saved!"
                : "Found item report saved safely!"}
            </b>
          </div>
          <p className="vision-subcopy">
            {lastSubmittedItem.item_type === "lost"
              ? "We can now check recent found reports on campus for possible matches."
              : "Your private ownership clue stays hidden and will only be used to verify the owner."}
          </p>
          <div className="vision-actions">
            {lastSubmittedItem.item_type === "lost" && (
              <button
                className="primary"
                onClick={() => onInvestigate(lastSubmittedItem)}
              >
                Search for Possible Matches <ArrowRight size={15} />
              </button>
            )}
            <button className="secondary" onClick={onBack}>
              Back to Dashboard
            </button>
          </div>
        </div>
      )}

      <form onSubmit={handleFormSubmit} className="report-form">
        <label>
          Item Name
          <input
            required
            minLength={2}
            value={form.title}
            onChange={(e) => update("title", e.target.value)}
            placeholder={
              isFound
                ? "e.g. White Oppo Charger"
                : "e.g. Black Wireless Earbuds"
            }
          />
        </label>

        <div className="two-col">
          <label>
            Category
            <select
              value={form.category}
              onChange={(e) => update("category", e.target.value)}
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
          <label>
            {isFound ? "Found Location" : "Lost Campus Location"}
            <input
              required
              minLength={2}
              value={form.location}
              onChange={(e) => update("location", e.target.value)}
              placeholder="e.g. Central Library 2nd Floor"
            />
          </label>
        </div>

        <label>
          Description
          <textarea
            required
            minLength={5}
            rows="3"
            value={form.description}
            onChange={(e) => update("description", e.target.value)}
            placeholder="Color, brand, scratches, case type, or other visible details..."
          />
        </label>

        <label>
          {isFound ? "Found Date & Time" : "Lost Date & Time"}
          <input
            required
            type="datetime-local"
            value={form.reported_at}
            onChange={(e) => update("reported_at", e.target.value)}
          />
        </label>

        {isFound && (
          <label className="private-field">
            <span>
              Private Ownership Clue <b>NEVER SHOWN PUBLICLY</b>
            </span>
            <input
              required
              minLength={3}
              value={form.private_clue}
              onChange={(e) => update("private_clue", e.target.value)}
              placeholder="e.g. Gold star sticker inside the lid"
            />
            <small>
              Used only during ownership verification. Do not repeat this clue in the public
              description.
            </small>
          </label>
        )}

        <div className="contact-fieldset">
          <span className="eyebrow">REPORTER CONTACT DETAILS (INVESTIGATOR-ONLY)</span>
          <div className="two-col">
            <label>
              Your Name
              <input
                required
                minLength={2}
                value={form.reporter_name || ""}
                onChange={(e) => update("reporter_name", e.target.value)}
                placeholder="e.g. Priya Sharma"
              />
            </label>
            <label>
              Email Address
              <input
                type="email"
                value={form.reporter_email || ""}
                onChange={(e) => update("reporter_email", e.target.value)}
                placeholder="e.g. priya@campus.edu"
              />
            </label>
          </div>
          <div className="two-col">
            <label>
              WhatsApp Phone (Optional)
              <input
                value={form.reporter_phone || ""}
                onChange={(e) => update("reporter_phone", e.target.value)}
                placeholder="e.g. +919876543210"
              />
            </label>
            <label>
              Preferred Contact Method
              <select
                value={form.preferred_channel || "email"}
                onChange={(e) => update("preferred_channel", e.target.value)}
              >
                <option value="email">Email</option>
                <option value="whatsapp">WhatsApp</option>
                <option value="both">Both Email &amp; WhatsApp</option>
              </select>
            </label>
          </div>
          <label className="consent-inline">
            <input
              type="checkbox"
              checked={form.contact_consent ?? true}
              onChange={(e) => update("contact_consent", e.target.checked)}
            />
            <span>I consent to campus investigators contacting me if a potential match is found.</span>
          </label>
        </div>

        <label className="upload">
          {preview ? (
            <img src={preview} alt="Preview" className="upload-preview" />
          ) : (
            <UploadCloud size={24} />
          )}
          <b>{form.image ? form.image.name : "Upload Item Photo"}</b>
          <span>JPG, PNG, or WEBP · max 5 MB</span>
          <input
            required
            type="file"
            accept="image/png,image/jpeg,image/webp,image/*"
            onChange={(e) => onFileChange(e.target.files?.[0] || null)}
          />
        </label>

        <button className="primary full" disabled={busy}>
          {busy
            ? "Saving Report..."
            : isFound
            ? "Submit Found Report"
            : "Submit Lost Report"}
          <ArrowRight size={16} />
        </button>
      </form>
    </section>
  );
}
