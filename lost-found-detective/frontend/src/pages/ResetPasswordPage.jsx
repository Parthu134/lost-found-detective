import { useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Eye,
  EyeOff,
  Loader2,
  Lock,
  Search,
} from "lucide-react";
import { supabase } from "../config/supabase";
import { useDetective } from "../context/DetectiveContext";

export function ResetPasswordPage() {
  const { setRecoveryMode, navigate, signOut } = useDetective();
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  async function handleUpdatePassword(e) {
    e.preventDefault();
    if (!supabase) return;
    setError("");
    if (password.length < 8) {
      setError("New password must be at least 8 characters long.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setBusy(true);
    try {
      const { error: updErr } = await supabase.auth.updateUser({ password });
      if (updErr) throw updErr;
      setDone(true);
      setRecoveryMode(false);
      await supabase.auth.signOut();
    } catch (err) {
      setError(
        err.message || "Could not update password. Your reset link may have expired."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="verify-page-shell">
      <div className="verify-page-card">
        <div className="verify-brand-row">
          <div className="brand-icon">
            <Search size={20} />
          </div>
          <div>
            <b>Findly</b>
            <small>PASSWORD RECOVERY</small>
          </div>
        </div>

        <div className="verify-illustration">
          <Lock size={30} />
        </div>

        <h1>Set a New Password</h1>
        <p className="verify-lead">
          Choose a strong password for your Findly account.
        </p>

        {error && (
          <div className="alert error">
            <AlertCircle size={17} />
            <span>{error}</span>
          </div>
        )}

        {done ? (
          <>
            <div className="alert success">
              <CheckCircle2 size={17} />
              <span>Your password has been updated securely.</span>
            </div>
            <button
              className="auth-submit-btn"
              onClick={() => navigate("/login", { replace: true })}
            >
              Return to Login
            </button>
          </>
        ) : (
          <form onSubmit={handleUpdatePassword} className="report-form" style={{ textAlign: "left" }}>
            <label>
              New Password
              <div className="input-with-icon">
                <Lock size={15} />
                <input
                  required
                  minLength={8}
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Min 8 characters"
                />
                <button
                  type="button"
                  className="eye-btn"
                  onClick={() => setShowPassword((s) => !s)}
                  aria-label="Toggle password visibility"
                >
                  {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
            </label>
            <label>
              Confirm New Password
              <input
                required
                minLength={8}
                type={showPassword ? "text" : "password"}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Repeat new password"
              />
            </label>
            <button className="auth-submit-btn" disabled={busy}>
              {busy ? (
                <>
                  <Loader2 size={16} className="spin" /> Updating Password...
                </>
              ) : (
                "Update Password"
              )}
            </button>
          </form>
        )}

        <div className="verify-footer-links">
          <button
            type="button"
            className="auth-text-link"
            onClick={async () => {
              setRecoveryMode(false);
              await signOut();
              navigate("/login", { replace: true });
            }}
          >
            <ArrowLeft size={14} /> Back to Login
          </button>
        </div>
      </div>
    </div>
  );
}
