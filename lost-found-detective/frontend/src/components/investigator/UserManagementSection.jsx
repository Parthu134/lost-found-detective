import { Building2, Loader2, Mail, Phone, ShieldCheck, Users } from "lucide-react";

function getUserInitials(fullName, email) {
  const source = (fullName || email || "U").trim();
  const parts = source.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

export function UserManagementSection({ users, busy, pendingRoleUserId, onChangeRole }) {
  return (
    <div className="panel-card users-panel">
      <div className="users-header-row">
        <div className="roster-head">
          <Users size={19} />
          <div>
            <span className="eyebrow">ADMINISTRATION</span>
            <h2 style={{ margin: "2px 0 0" }}>User &amp; Role Management</h2>
          </div>
        </div>
        <span className="users-count-pill">
          {users.length} Registered {users.length === 1 ? "User" : "Users"}
        </span>
      </div>
      <p className="detail-desc">
        Manage campus member permissions across Student, Investigator, and Administrator roles. Role
        changes persist directly to Supabase Auth and database profiles.
      </p>

      {users.length === 0 ? (
        <div className="empty compact" style={{ marginTop: 14 }}>
          <Users size={28} />
          <b>No campus users found</b>
          <span>Registered students and staff accounts will appear here once created.</span>
        </div>
      ) : (
        <div className="users-table-wrap">
          <table className="users-table">
            <thead>
              <tr>
                <th>User</th>
                <th>Contact</th>
                <th>Institution</th>
                <th>Current Role</th>
                <th>Assign Role</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => {
                const isSavingRow = pendingRoleUserId === u.user_id;
                const roleClass = u.role || "student";
                return (
                  <tr key={u.user_id}>
                    <td>
                      <div className="user-cell">
                        <span className={`user-avatar ${roleClass}`}>
                          {getUserInitials(u.full_name, u.email)}
                        </span>
                        <div className="user-name-wrap">
                          <b>{u.full_name || "Campus Member"}</b>
                          <small>
                            {u.email_confirmed ? "Verified account" : "Pending verification"}
                          </small>
                        </div>
                      </div>
                    </td>
                    <td>
                      <div className="contact-cell">
                        <span className="contact-line">
                          <Mail size={13} /> {u.email || "No email"}
                        </span>
                        <span className={`contact-line ${u.phone_whatsapp ? "" : "muted"}`}>
                          <Phone size={13} /> {u.phone_whatsapp || "No phone"}
                        </span>
                      </div>
                    </td>
                    <td>
                      <span className="contact-line">
                        <Building2 size={13} /> {u.institution || "Not specified"}
                      </span>
                    </td>
                    <td>
                      <span className={`role-badge ${roleClass}`}>
                        {u.role === "admin" && <ShieldCheck size={12} />}
                        {u.role}
                      </span>
                    </td>
                    <td>
                      <div className="role-action-wrap">
                        <select
                          className="role-select"
                          aria-label={`Assign role for ${u.full_name || u.email}`}
                          value={u.role}
                          disabled={Boolean(pendingRoleUserId) || busy}
                          onChange={(e) => onChangeRole(u.user_id, e.target.value)}
                        >
                          <option value="student">Student</option>
                          <option value="investigator">Investigator</option>
                          <option value="admin">Admin</option>
                        </select>
                        {isSavingRow && <Loader2 size={15} className="spin" />}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
