import {
  Activity,
  ClipboardCheck,
  FileSearch,
  FolderSearch,
  LayoutDashboard,
  LogOut,
  Package,
  PlusCircle,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  UploadCloud,
  Users,
} from "lucide-react";
import { useDetective } from "../../context/DetectiveContext";

export function Sidebar() {
  const {
    authUser,
    isStaff,
    isAdmin,
    page,
    setPage,
    investigatorTab,
    setInvestigatorTab,
    openReportPage,
    signOut,
    apiHealth,
  } = useDetective();

  if (isStaff) {
    return (
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <ShieldCheck size={20} />
          </div>
          <div>
            <b>Findly</b>
            <small>{isAdmin ? "ADMIN CONSOLE" : "INVESTIGATOR CONSOLE"}</small>
          </div>
        </div>

        <div className="side-label">INVESTIGATION WORKSPACE</div>
        <button
          className={`nav-btn ${investigatorTab === "overview" ? "active" : ""}`}
          onClick={() => setInvestigatorTab("overview")}
        >
          <LayoutDashboard size={17} /> <span>Overview</span>
        </button>
        <button
          className={`nav-btn ${investigatorTab === "lost" ? "active" : ""}`}
          onClick={() => setInvestigatorTab("lost")}
        >
          <FolderSearch size={17} /> <span>Lost Items</span>
        </button>
        <button
          className={`nav-btn ${investigatorTab === "found" ? "active" : ""}`}
          onClick={() => setInvestigatorTab("found")}
        >
          <Package size={17} /> <span>Found Items</span>
        </button>
        <button
          className={`nav-btn ${investigatorTab === "investigation" ? "active" : ""}`}
          onClick={() => setInvestigatorTab("investigation")}
        >
          <Sparkles size={17} /> <span>Investigation Results</span>
        </button>
        <button
          className={`nav-btn ${investigatorTab === "reviews" ? "active" : ""}`}
          onClick={() => setInvestigatorTab("reviews")}
        >
          <FileSearch size={17} /> <span>Match Review</span>
        </button>
        <button
          className={`nav-btn ${investigatorTab === "verification" ? "active" : ""}`}
          onClick={() => setInvestigatorTab("verification")}
        >
          <ShieldCheck size={17} /> <span>Verification Review</span>
        </button>
        <button
          className={`nav-btn ${investigatorTab === "recovery" ? "active" : ""}`}
          onClick={() => setInvestigatorTab("recovery")}
        >
          <ClipboardCheck size={17} /> <span>Recovery &amp; Audit</span>
        </button>

        {isAdmin && (
          <>
            <div className="side-label side-gap">ADMINISTRATION</div>
            <button
              className={`nav-btn ${investigatorTab === "users" ? "active" : ""}`}
              onClick={() => setInvestigatorTab("users")}
            >
              <Users size={17} /> <span>User Management</span>
            </button>
            <button
              className={`nav-btn ${investigatorTab === "settings" ? "active" : ""}`}
              onClick={() => setInvestigatorTab("settings")}
            >
              <Settings size={17} /> <span>Settings</span>
            </button>
          </>
        )}

        <div className="sidebar-bottom">
          <div className="secure">
            <Activity size={17} />
            <span>
              <b>{authUser?.full_name || "Staff"}</b>
              <small>Role: {authUser?.role?.toUpperCase()}</small>
            </span>
          </div>
          <button className="nav-btn staff-btn" onClick={signOut}>
            <LogOut size={15} /> <span>Sign Out</span>
          </button>
        </div>
      </aside>
    );
  }

  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon">
          <Search size={20} />
        </div>
        <div>
          <b>Findly</b>
          <small>CAMPUS LOST &amp; FOUND</small>
        </div>
      </div>

      <div className="side-label">WORKSPACE</div>
      <button
        className={`nav-btn ${page === "dashboard" ? "active" : ""}`}
        onClick={() => setPage("dashboard")}
      >
        <LayoutDashboard size={17} /> <span>Dashboard</span>
      </button>
      <button
        className={`nav-btn ${page === "lost-items" ? "active" : ""}`}
        onClick={() => setPage("lost-items")}
      >
        <FolderSearch size={17} /> <span>Lost Items</span>
      </button>
      <button
        className={`nav-btn ${page === "found-items" ? "active" : ""}`}
        onClick={() => setPage("found-items")}
      >
        <Package size={17} /> <span>Found Items</span>
      </button>
      <button
        className={`nav-btn ${page === "report-lost" ? "active" : ""}`}
        onClick={() => openReportPage("lost")}
      >
        <PlusCircle size={17} /> <span>Report Lost Item</span>
      </button>
      <button
        className={`nav-btn ${page === "report-found" ? "active" : ""}`}
        onClick={() => openReportPage("found")}
      >
        <UploadCloud size={17} /> <span>Report Found Item</span>
      </button>
      <button
        className={`nav-btn ${page === "my-matches" ? "active" : ""}`}
        onClick={() => setPage("my-matches")}
      >
        <Sparkles size={17} /> <span>My Potential Matches</span>
      </button>

      <div className="sidebar-bottom">
        <div className="secure">
          <ShieldCheck size={17} />
          <span>
            <b>{authUser?.full_name || "Student"}</b>
            <small>{authUser?.email || "Private clues stay hidden"}</small>
          </span>
        </div>

        <button className="nav-btn staff-btn" onClick={signOut}>
          <LogOut size={15} /> <span>Sign Out</span>
        </button>

        <div className="health-pill">
          <span className={`dot ${apiHealth?.supabase_connected ? "ok" : "warn"}`} />
          {apiHealth?.supabase_connected ? "Campus Service Online" : "Checking Connection"}
        </div>
      </div>
    </aside>
  );
}
