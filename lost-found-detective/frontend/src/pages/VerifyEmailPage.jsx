import { useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Loader2,
  MailCheck,
  RefreshCw,
  Search,
} from "lucide-react";
import { supabase } from "../config/supabase";
import { useDetective } from "../context/DetectiveContext";

export function VerifyEmailPage() {
  const {
    authUser,
    pendingVerificationEmail,
    setPendingVerificationEmail,
    authCallbackError,
    setAuthCallbackError,
    navigate,
    signOut,
  } = useDetective();

  const [emailInput, setEmailInput] = useState(
    () => pendingVerificationEmail || authUser?.email || ""
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const displayEmail = pendingVerificationEmail || authUser?.email || emailInput;

  async function handleResend(e) {
    e.preventDefault();
    const targetEmail = (displayEmail || emailInput).trim();
    if (!targetEmail) {
      setError("Please enter your registered email address.");
      return;
    }
    if (!supabase) {
      setError("Supabase Auth is not configured.");
      return;
    }

    setBusy(true);
    setError("");
    setNotice("");
    setAuthCallbackError("");
    try {
      setPendingVerificationEmail(targetEmail);
      const { error: resendErr } = await supabase.auth.resend({
        type: "signup",
        email: targetEmail,
        options: {
          emailRedirectTo: `${window.location.origin}/verify-email`,
        },
      });
      if (resendErr) throw resendErr;
      setNotice(`Verification email resent to ${targetEmail}. Please check your inbox.`);
    } catch (err) {
      setError(err.message || "Could not resend verification email.");
    } finally {
      setBusy(false);
    }
  }

  async function handleCheckVerified() {
    if (!supabase) return;
    setBusy(true);
    setError("");
    try {
      const { data, error: refErr } = await supabase.auth.refreshSession();
      if (refErr) throw refErr;
      if (data?.user?.email_confirmed_at || data?.user?.confirmed_at) {
        setNotice("Email verified! Redirecting to your Student Dashboard...");
        navigate("/dashboard", { replace: true });
      } else {
        setError("Your email is not verified yet. Please click the link sent to your inbox.");
      }
    } catch (err) {
      setError(err.message || "Please sign in after clicking the verification link in your email.");
    } finally {
      setBusy(false);
    }
  }

  async function handleBackToLogin() {
    if (authUser) {
      await signOut();
    } else {
      navigate("/login");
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
            <small>CAMPUS LOST &amp; FOUND</small>
          </div>
        </div>

        <div className="verify-illustration">
          <MailCheck size={34} />
        </div>

        <h1>Verify Your Email Address</h1>
        <p className="verify-lead">
          We&apos;ve sent a verification link to your registered email address.
        </p>

        {displayEmail && (
          <div className="registered-email-pill">{displayEmail}</div>
        )}

        {(authCallbackError || error) && (
          <div className="alert error">
            <AlertCircle size={17} />
            <span>
              {authCallbackError
                ? `Verification link error: ${authCallbackError}. Request a new verification email below.`
                : error}
            </span>
          </div>
        )}

        {notice && (
          <div className="alert success">
            <CheckCircle2 size={17} />
            <span>{notice}</span>
          </div>
        )}

        <form onSubmit={handleResend} className="verify-actions-form">
          {!displayEmail && (
            <label style={{ textAlign: "left" }}>
              Registered Email Address
              <input
                required
                type="email"
                value={emailInput}
                onChange={(e) => setEmailInput(e.target.value)}
                placeholder="student@campus.edu"
              />
            </label>
          )}

          <button className="auth-submit-btn" disabled={busy}>
            {busy ? (
              <>
                <Loader2 size={16} className="spin" /> Sending...
              </>
            ) : (
              <>
                <RefreshCw size={15} /> Resend Verification Email
              </>
            )}
          </button>

          {authUser && (
            <button
              type="button"
              className="secondary full"
              disabled={busy}
              onClick={handleCheckVerified}
            >
              I&apos;ve Verified My Email — Continue
            </button>
          )}
        </form>

        <div className="verify-footer-links">
          <button
            type="button"
            className="auth-text-link"
            onClick={handleBackToLogin}
          >
            <ArrowLeft size={14} /> Back to Login
          </button>
        </div>
      </div>
    </div>
  );
}
