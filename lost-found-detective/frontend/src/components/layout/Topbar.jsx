import { RefreshCw, UserCheck } from "lucide-react";
import { useDetective } from "../../context/DetectiveContext";

const STUDENT_META = {
  dashboard: { eyebrow: "STUDENT WORKSPACE", title: "Student Dashboard" },
  "lost-items": { eyebrow: "MY REPORTS", title: "Lost Items" },
  "found-items": { eyebrow: "MY REPORTS", title: "Found Items" },
  "report-lost": { eyebrow: "MISSING ITEM REPORT", title: "Report Lost Item" },
  "report-found": { eyebrow: "FOUND ITEM REPORT", title: "Report Found Item" },
  "my-matches": { eyebrow: "APPROVED POTENTIAL MATCHES", title: "My Potential Matches" },
};

const STAFF_META = {
  overview: { eyebrow: "INVESTIGATION WORKSPACE", title: "Investigator Overview" },
  lost: { eyebrow: "ALL CAMPUS REPORTS", title: "Lost Items Management" },
  found: { eyebrow: "ALL CAMPUS REPORTS", title: "Found Items Management" },
  investigation: { eyebrow: "CAMPUS INVESTIGATION", title: "Investigation Results" },
  reviews: { eyebrow: "DECISION & COMMUNICATION", title: "Match Review" },
  verification: { eyebrow: "CLAIMANT CHECKS", title: "Verification Review" },
  recovery: { eyebrow: "HANDOVERS & TRAIL", title: "Recovery & Audit" },
  users: { eyebrow: "ADMINISTRATION", title: "User Management" },
  settings: { eyebrow: "ADMINISTRATION", title: "System Settings" },
};

export function Topbar() {
  const {
    isStaff,
    page,
    investigatorTab,
    authUser,
    loadingData,
    refreshActiveWorkspace,
  } = useDetective();

  const meta = isStaff
    ? STAFF_META[investigatorTab] || STAFF_META.overview
    : STUDENT_META[page] || STUDENT_META.dashboard;

  return (
    <header className="topbar">
      <div>
        <span className="eyebrow">{meta.eyebrow}</span>
        <h1>{meta.title}</h1>
      </div>
      <div className="topbar-actions">
        {authUser && (
          <span className="student-badge">
            <UserCheck size={14} /> {authUser.full_name} ({authUser.role})
          </span>
        )}
        <button
          className="icon-btn"
          onClick={refreshActiveWorkspace}
          title="Refresh data"
        >
          <RefreshCw size={17} className={loadingData ? "spin" : ""} />
        </button>
      </div>
    </header>
  );
}
