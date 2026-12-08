import { useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  Eye,
  EyeOff,
  Loader2,
  Lock,
  Search,
  ShieldCheck,
  User,
} from "lucide-react";
import { useDetective } from "../context/DetectiveContext";

export function AdminLoginPage() {
  const { signInAsAdmin, navigate, busy, error, setError } = useDetective();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  // Clear any stale student-session error when opening Admin Login
  useEffect(() => {
    setError("");
  }, [setError]);

  async function handleSubmit(e) {
    e.preventDefault();
    if (busy) return;
    setError("");
    if (!username.trim() || !password) {
      setError("Please enter both Admin Username and Admin Password.");
      return;
    }
    await signInAsAdmin({ username: username.trim(), password });
  }

  return (
    <div className="admin-auth-shell">
      <div className="admin-auth-card">
        <div className="admin-auth-brand">
          <div className="brand-icon">
            <Search size={20} />
          </div>
          <div>
            <b>Findly</b>
            <small>INVESTIGATION COMMAND CENTER</small>
          </div>
        </div>

        <div className="admin-shield-pill">
          <ShieldCheck size={15} /> RESTRICTED STAFF ACCESS
        </div>

        <h1>Administrator Login</h1>
        <p className="admin-auth-sub">
          Access the Findly Investigation Command Center.
        </p>

        {error && (
          <div className="alert error">
            <AlertCircle size={17} />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="report-form" noValidate>
          <label>
            Admin Username
            <div className="input-with-icon">
              <User size={15} />
              <input
                required
                autoComplete="username"
                value={username}
                onChange={(e) => {
                  setUsername(e.target.value);
                  if (error) setError("");
                }}
                placeholder="Enter username or staff email"
              />
            </div>
          </label>

          <label>
            Admin Password
            <div className="input-with-icon">
              <Lock size={15} />
              <input
                required
                autoComplete="current-password"
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  if (error) setError("");
                }}
                placeholder="Enter administrator password"
              />
              <button
                type="button"
                className="eye-btn"
                onClick={() => setShowPassword((s) => !s)}
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
              </button>
            </div>
          </label>

          <button className="auth-submit-btn" disabled={busy}>
            {busy ? (
              <>
                <Loader2 size={16} className="spin" /> Verifying Credentials...
              </>
            ) : (
              <>
                <ShieldCheck size={16} /> Login as Administrator
              </>
            )}
          </button>
        </form>

        <div className="admin-back-row">
          <button
            type="button"
            className="auth-text-link"
            onClick={() => {
              setError("");
              navigate("/login");
            }}
          >
            <ArrowLeft size={14} /> Back to Student Login
          </button>
        </div>
      </div>
    </div>
  );
}
