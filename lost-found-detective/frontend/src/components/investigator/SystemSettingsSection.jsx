export function SystemSettingsSection({ settings }) {
  return (
    <div className="panel-card">
      <span className="eyebrow">ADMINISTRATION</span>
      <h2>Backend Integration Status</h2>
      <div className="inv-meta-grid" style={{ marginTop: 14 }}>
        <span>
          <b>Supabase Connected:</b> {settings?.supabase_configured ? "Configured" : "Missing"}
        </span>
        <span>
          <b>Key Mode:</b> {settings?.key_mode || "—"}
        </span>
        <span>
          <b>Email Provider (SMTP/Resend):</b>{" "}
          {settings?.email_configured ? "Configured" : "Not configured"}
        </span>
        <span>
          <b>WhatsApp Provider (Cloud/Twilio):</b>{" "}
          {settings?.whatsapp_configured ? "Configured" : "Not configured"}
        </span>
        <span>
          <b>Storage Bucket:</b> {settings?.bucket || "items"}
        </span>
        <span>
          <b>Sentence Transformers:</b>{" "}
          {settings?.sentence_transformers_enabled ? "Enabled" : "TF-IDF Hybrid"}
        </span>
      </div>
    </div>
  );
}
