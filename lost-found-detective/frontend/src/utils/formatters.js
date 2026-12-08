export function localDateTimeInputValue() {
  const now = new Date();
  const offsetMs = now.getTimezoneOffset() * 60000;
  return new Date(now.getTime() - offsetMs).toISOString().slice(0, 16);
}

export function createEmptyReportForm(type = "lost", profile = null) {
  return {
    item_type: type,
    title: "",
    category: "Electronics",
    description: "",
    location: "",
    reported_at: localDateTimeInputValue(),
    private_clue: "",
    reporter_name: profile?.full_name || "",
    reporter_email: profile?.email || "",
    reporter_phone: profile?.phone_whatsapp || "",
    preferred_channel: profile?.preferred_channel || "email",
    contact_consent: profile?.contact_consent ?? true,
    image: null,
  };
}

export function rgbCss(rgb) {
  if (!Array.isArray(rgb) || rgb.length < 3) return "#cbd5e1";
  return `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`;
}

export function formatDateTime(value) {
  if (!value) return "Time not provided";
  const dt = new Date(value);
  if (Number.isNaN(dt.getTime())) return value;
  return dt.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
}
