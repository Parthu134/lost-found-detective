import { useState } from "react";
import { LogOut, UserCircle2 } from "lucide-react";
import { useDetective } from "../../context/DetectiveContext";

export function StudentProfileBar() {
  const {
    studentProfile,
    saveStudentProfile,
    clearStudentProfile,
    busy,
  } = useDetective();

  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({
    full_name: studentProfile?.full_name || "",
    email: studentProfile?.email || "",
    phone_whatsapp: studentProfile?.phone_whatsapp || "",
    preferred_channel: studentProfile?.preferred_channel || "email",
    contact_consent: studentProfile?.contact_consent ?? true,
  });

  if (studentProfile && !editing) {
    return (
      <div className="panel-card student-profile-bar">
        <div className="profile-bar-left">
          <UserCircle2 size={22} />
          <div>
            <b>Signed in as {studentProfile.full_name}</b>
            <small>
              {studentProfile.email || "No email"}
              {studentProfile.phone_whatsapp ? ` · WhatsApp: ${studentProfile.phone_whatsapp}` : ""}
              {" · "}Preferred: {studentProfile.preferred_channel}
            </small>
          </div>
        </div>
        <div className="profile-bar-actions">
          <button className="secondary" onClick={() => setEditing(true)}>
            Switch / Edit Profile
          </button>
          <button className="secondary" onClick={clearStudentProfile}>
            <LogOut size={14} /> Sign Out
          </button>
        </div>
      </div>
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const ok = await saveStudentProfile(form);
    if (ok) setEditing(false);
  }

  return (
    <div className="panel-card student-profile-card">
      <div className="profile-card-head">
        <UserCircle2 size={20} />
        <div>
          <b>{studentProfile ? "Update Student Profile" : "Identify Yourself to View Your Reports"}</b>
          <small>
            Your email and WhatsApp number are kept private and visible only to authorized campus
            investigators if a match is found.
          </small>
        </div>
      </div>
      <form onSubmit={handleSubmit} className="profile-form-grid">
        <input
          required
          minLength={2}
          value={form.full_name}
          onChange={(e) => setForm((f) => ({ ...f, full_name: e.target.value }))}
          placeholder="Your full name (e.g. Student A)"
        />
        <input
          type="email"
          value={form.email}
          onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
          placeholder="Campus email (e.g. alice@campus.edu)"
        />
        <input
          value={form.phone_whatsapp}
          onChange={(e) => setForm((f) => ({ ...f, phone_whatsapp: e.target.value }))}
          placeholder="WhatsApp phone (+91...)"
        />
        <select
          value={form.preferred_channel}
          onChange={(e) => setForm((f) => ({ ...f, preferred_channel: e.target.value }))}
        >
          <option value="email">Prefer Email</option>
          <option value="whatsapp">Prefer WhatsApp</option>
          <option value="both">Email &amp; WhatsApp</option>
        </select>
        <label className="consent-inline">
          <input
            type="checkbox"
            checked={form.contact_consent}
            onChange={(e) => setForm((f) => ({ ...f, contact_consent: e.target.checked }))}
          />
          <span>I consent to receive match updates</span>
        </label>
        <div className="profile-form-btns">
          <button className="primary" disabled={busy}>
            {busy ? "Saving..." : "Continue as Student"}
          </button>
          {editing && (
            <button type="button" className="secondary" onClick={() => setEditing(false)}>
              Cancel
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
