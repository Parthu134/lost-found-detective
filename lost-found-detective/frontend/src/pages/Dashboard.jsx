import { ArrowRight, Bell, Clock3, Compass, MapPin, Package, Sparkles } from "lucide-react";
import { useDetective } from "../context/DetectiveContext";
import { formatDateTime } from "../utils/formatters";

export function Dashboard() {
  const {
    authUser,
    studentDashboard,
    studentMatches,
    setPage,
  } = useDetective();

  const stats = studentDashboard?.stats || {
    my_lost_reports: 0,
    my_found_reports: 0,
    possible_matches: 0,
    items_recovered: 0,
  };
  const activity = studentDashboard?.recent_activity || [];

  return (
    <>
      <section className="hero">
        <div className="hero-copy">
          <span className="pill">
            <Sparkles size={13} /> STUDENT RECOVERY PORTAL
          </span>
          <h2>
            Welcome back,
            <br />
            <em>{authUser?.full_name || "Student"}.</em>
          </h2>
          <p>
            Track the items you reported lost or found on campus. When our investigation team
            approves a possible match, it will appear in My Potential Matches for verification.
          </p>
          <div className="hero-ctas">
            <button className="primary" onClick={() => setPage("my-matches")}>
              My Potential Matches <ArrowRight size={16} />
            </button>
          </div>
        </div>
        <div className="hero-art">
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="floating-card">
            <div className="float-icon">
              <Compass size={21} />
            </div>
            <b>Campus Protection</b>
            <small>Private clues stay protected</small>
            <div className="scan-line" />
          </div>
        </div>
      </section>

      {studentMatches.length > 0 && (
        <div className="match-alert-banner">
          <div className="alert-left">
            <div className="bell-badge">
              <Bell size={18} />
            </div>
            <div>
              <b>Approved Potential Match Available</b>
              <p>
                You have {studentMatches.length} investigator-approved potential match(es) ready
                for review and ownership verification.
              </p>
            </div>
          </div>
          <button className="primary" onClick={() => setPage("my-matches")}>
            Open My Potential Matches <ArrowRight size={15} />
          </button>
        </div>
      )}

      <section className="stats">
        <div className="stat">
          <span>My Lost Reports</span>
          <b>{stats.my_lost_reports}</b>
          <small>Submitted by you</small>
        </div>
        <div className="stat">
          <span>My Found Reports</span>
          <b>{stats.my_found_reports}</b>
          <small>Logged on campus</small>
        </div>
        <div className="stat">
          <span>Possible Matches</span>
          <b>{stats.possible_matches}</b>
          <small>Approved for your review</small>
        </div>
        <div className="stat">
          <span>Items Recovered</span>
          <b>{stats.items_recovered}</b>
          <small>Verified &amp; returned</small>
        </div>
      </section>

      <div className="panel-card">
        <span className="eyebrow">MY RECENT ACTIVITY</span>
        <h2>Recent Report Activity</h2>
        {activity.length === 0 ? (
          <div className="empty compact" style={{ marginTop: 12 }}>
            <Package size={28} />
            <b>No reports submitted yet</b>
            <span>Use Report Lost Item or Report Found Item in the sidebar to submit a report.</span>
          </div>
        ) : (
          <div className="activity-feed">
            {activity.map((act) => (
              <div key={act.id} className="activity-row">
                <div>
                  <b>
                    {act.type === "lost" ? "LOST" : "FOUND"}: {act.title}
                  </b>
                  <small>
                    <MapPin size={12} /> {act.location} · Status: <strong>{act.status_label}</strong>
                  </small>
                </div>
                <span className="act-time">
                  <Clock3 size={12} /> {formatDateTime(act.timestamp)}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
