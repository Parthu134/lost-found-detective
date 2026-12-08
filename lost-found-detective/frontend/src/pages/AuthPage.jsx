import { useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Eye,
  EyeOff,
  Loader2,
  Lock,
  Mail,
  Phone,
  Search,
  Shield,
  ShieldCheck,
  UserPlus,
} from "lucide-react";
import { isSupabaseConfigured, supabase } from "../config/supabase";
import { useDetective } from "../context/DetectiveContext";

export function AuthPage({ initialMode = "login" }) {
  const { navigate, setPendingVerificationEmail, routePath } = useDetective();

  const activeMode =
    routePath === "/register"
      ? "register"
      : routePath === "/forgot-password"
      ? "forgot"
      : initialMode;

  const [loginMethod, setLoginMethod] = useState("email"); // email | phone
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // Login fields
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [otpCode, setOtpCode] = useState("");

  // Registration fields
  const [fullName, setFullName] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regPhone, setRegPhone] = useState("");
  const [institution, setInstitution] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [consent, setConsent] = useState(false);

  async function handleLogin(e) {
    e.preventDefault();
    if (!supabase) {
      setError("Supabase Auth is not configured in frontend environment variables.");
      return;
    }
    setBusy(true);
    setError("");
    setNotice("");

    try {
      if (loginMethod === "email") {
        if (!email.trim() || !password) {
          throw new Error("Please enter both your email address and password.");
        }
        const { data, error: authErr } = await supabase.auth.signInWithPassword({
          email: email.trim(),
          password,
        });
        if (authErr) {
          if ((authErr.message || "").toLowerCase().includes("email not confirmed")) {
            setPendingVerificationEmail(email.trim());
            navigate("/verify-email");
            return;
          }
          throw authErr;
        }
        if (data?.user && !data.user.email_confirmed_at && !data.user.confirmed_at) {
          setPendingVerificationEmail(data.user.email || email.trim());
          navigate("/verify-email");
        }
      } else {
        if (!phone.trim()) {
          throw new Error("Please enter your phone number in international format (e.g. +91...).");
        }
        if (!otpSent) {
          const { error: otpErr } = await supabase.auth.signInWithOtp({
            phone: phone.trim(),
          });
          if (otpErr) throw otpErr;
          setOtpSent(true);
          setNotice("Verification OTP sent to your phone number.");
        } else {
          if (!otpCode.trim()) throw new Error("Please enter the SMS OTP code.");
          const { error: verifyErr } = await supabase.auth.verifyOtp({
            phone: phone.trim(),
            token: otpCode.trim(),
            type: "sms",
          });
          if (verifyErr) throw verifyErr;
        }
      }
    } catch (err) {
      setError(err.message || "Sign in failed. Please check your credentials.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRegister(e) {
    e.preventDefault();
    if (!supabase) {
      setError("Supabase Auth is not configured in frontend environment variables.");
      return;
    }
    setError("");
    setNotice("");

    if (fullName.trim().length < 2) {
      setError("Please enter your full name.");
      return;
    }
    if (!regEmail.trim()) {
      setError("Please enter a valid campus email address.");
      return;
    }
    if (!regPhone.trim()) {
      setError("Please enter your phone number.");
      return;
    }
    if (regPassword.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    if (regPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (!consent) {
      setError("Please accept the Terms & Privacy Policy to create an account.");
      return;
    }

    setBusy(true);
    try {
      const cleanEmail = regEmail.trim().toLowerCase();
      const { data, error: signUpErr } = await supabase.auth.signUp({
        email: cleanEmail,
        password: regPassword,
        options: {
          emailRedirectTo: `${window.location.origin}/verify-email`,
          data: {
            full_name: fullName.trim(),
            phone_whatsapp: regPhone.trim(),
            institution: institution.trim(),
            contact_consent: true,
          },
        },
      });
      if (signUpErr) throw signUpErr;

      // Prevent duplicate account confusion when Supabase returns obfuscated user with empty identities
      if (data?.user && Array.isArray(data.user.identities) && data.user.identities.length === 0) {
        throw new Error("An account with this email address already exists. Please sign in.");
      }

      setPendingVerificationEmail(cleanEmail);
      if (!data?.session || !data.user?.email_confirmed_at) {
        navigate("/verify-email");
      }
    } catch (err) {
      setError(err.message || "Could not create account.");
    } finally {
      setBusy(false);
    }
  }

  async function handleForgotPassword(e) {
    e.preventDefault();
    if (!supabase) return;
    if (!email.trim()) {
      setError("Enter your registered email address to receive a reset link.");
      return;
    }
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const { error: resetErr } = await supabase.auth.resetPasswordForEmail(
        email.trim(),
        { redirectTo: `${window.location.origin}/reset-password` }
      );
      if (resetErr) throw resetErr;
      setNotice("Password reset instructions have been sent to your email address.");
    } catch (err) {
      setError(err.message || "Could not send password reset email.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-brand-panel">
        <div className="brand">
          <div className="brand-icon">
            <Search size={21} />
          </div>
          <div>
            <b>Findly</b>
            <small>CAMPUS LOST &amp; FOUND</small>
          </div>
        </div>

        <div className="auth-brand-copy">
          <span className="pill">
            <ShieldCheck size={13} /> SECURE CAMPUS RECOVERY
          </span>
          <h1>
            Reuniting campus
            <br />
            belongings <em>safely.</em>
          </h1>
          <p>
            Report lost or found items, verify ownership through private clues, and coordinate safe
            handovers with your campus Lost &amp; Found team.
          </p>
        </div>

        <div className="auth-trust-list">
          <div>
            <Lock size={16} /> Role-based student &amp; investigator workspaces
          </div>
          <div>
            <ShieldCheck size={16} /> Private ownership clues never exposed publicly
          </div>
          <div>
            <Mail size={16} /> Consent-based Email &amp; WhatsApp handover alerts
          </div>
        </div>
      </div>

      <div className="auth-card-wrap">
        <div className="auth-card">
          {!isSupabaseConfigured && (
            <div className="alert error">
              <AlertCircle size={17} />
              <span>VITE_SUPABASE_URL or VITE_SUPABASE_ANON_KEY is missing.</span>
            </div>
          )}

          {error && (
            <div className="alert error">
              <AlertCircle size={17} />
              <span>{error}</span>
            </div>
          )}
          {notice && (
            <div className="alert success">
              <CheckCircle2 size={17} />
              <span>{notice}</span>
            </div>
          )}

          {activeMode === "login" && (
            <>
              <div className="auth-header">
                <span className="eyebrow">WELCOME BACK</span>
                <h2>Sign in to Findly</h2>
                <p>Choose your sign-in method to access your campus workspace.</p>
              </div>

              <div className="segmented-tabs" role="tablist" aria-label="Login method">
                <button
                  type="button"
                  role="tab"
                  aria-selected={loginMethod === "email"}
                  className={`segmented-tab ${loginMethod === "email" ? "active" : ""}`}
                  onClick={() => {
                    setLoginMethod("email");
                    setError("");
                  }}
                >
                  <Mail size={15} /> Email &amp; Password
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={loginMethod === "phone"}
                  className={`segmented-tab ${loginMethod === "phone" ? "active" : ""}`}
                  onClick={() => {
                    setLoginMethod("phone");
                    setError("");
                  }}
                >
                  <Phone size={15} /> Phone OTP
                </button>
              </div>

              <form onSubmit={handleLogin} className="report-form">
                {loginMethod === "email" ? (
                  <>
                    <label>
                      Email Address
                      <div className="input-with-icon">
                        <Mail size={15} />
                        <input
                          required
                          type="email"
                          value={email}
                          onChange={(e) => setEmail(e.target.value)}
                          placeholder="student@campus.edu"
                        />
                      </div>
                    </label>
                    <label>
                      Password
                      <div className="input-with-icon">
                        <Lock size={15} />
                        <input
                          required
                          type={showPassword ? "text" : "password"}
                          value={password}
                          onChange={(e) => setPassword(e.target.value)}
                          placeholder="Enter your password"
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
                  </>
                ) : (
                  <>
                    <label>
                      Phone Number (International format)
                      <div className="input-with-icon">
                        <Phone size={15} />
                        <input
                          required
                          type="tel"
                          value={phone}
                          onChange={(e) => setPhone(e.target.value)}
                          placeholder="+919876543210"
                        />
                      </div>
                    </label>
                    {otpSent && (
                      <label>
                        Verification Code (OTP)
                        <input
                          required
                          value={otpCode}
                          onChange={(e) => setOtpCode(e.target.value)}
                          placeholder="6-digit SMS code"
                        />
                      </label>
                    )}
                  </>
                )}

                <button className="auth-submit-btn" disabled={busy}>
                  {busy ? (
                    <>
                      <Loader2 size={16} className="spin" /> Authenticating...
                    </>
                  ) : loginMethod === "phone" && !otpSent ? (
                    <>
                      Send Phone OTP <ArrowRight size={16} />
                    </>
                  ) : (
                    <>
                      Login <ArrowRight size={16} />
                    </>
                  )}
                </button>
              </form>

              <div className="auth-links">
                <button
                  type="button"
                  className="auth-text-link"
                  onClick={() => {
                    setError("");
                    setNotice("");
                    navigate("/forgot-password");
                  }}
                >
                  Forgot Password?
                </button>
                <button
                  type="button"
                  className="auth-text-link accent"
                  onClick={() => {
                    setError("");
                    setNotice("");
                    navigate("/register");
                  }}
                >
                  Create Account
                </button>
              </div>

              <div className="auth-divider">
                <span>OR</span>
              </div>

              <button
                type="button"
                className="admin-login-outline-btn"
                onClick={() => {
                  setError("");
                  setNotice("");
                  navigate("/admin/login");
                }}
              >
                <Shield size={16} /> Admin Login
              </button>
            </>
          )}

          {activeMode === "register" && (
            <>
              <div className="auth-header">
                <span className="eyebrow">STUDENT REGISTRATION</span>
                <h2>Create Student Account</h2>
                <p>Register with your campus email and phone number to get started.</p>
              </div>

              <form onSubmit={handleRegister} className="report-form">
                <label>
                  Full Name
                  <input
                    required
                    minLength={2}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Priya Sharma"
                  />
                </label>

                <div className="two-col">
                  <label>
                    Email Address
                    <input
                      required
                      type="email"
                      value={regEmail}
                      onChange={(e) => setRegEmail(e.target.value)}
                      placeholder="priya@campus.edu"
                    />
                  </label>
                  <label>
                    Phone Number
                    <input
                      required
                      type="tel"
                      value={regPhone}
                      onChange={(e) => setRegPhone(e.target.value)}
                      placeholder="+919876543210"
                    />
                  </label>
                </div>

                <label>
                  College / Institution
                  <input
                    value={institution}
                    onChange={(e) => setInstitution(e.target.value)}
                    placeholder="e.g. State Engineering College"
                  />
                </label>

                <div className="two-col">
                  <label>
                    Password
                    <div className="input-with-icon">
                      <input
                        required
                        minLength={8}
                        type={showPassword ? "text" : "password"}
                        value={regPassword}
                        onChange={(e) => setRegPassword(e.target.value)}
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
                    Confirm Password
                    <input
                      required
                      minLength={8}
                      type={showPassword ? "text" : "password"}
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="Repeat password"
                    />
                  </label>
                </div>

                <label className="consent-inline">
                  <input
                    type="checkbox"
                    checked={consent}
                    onChange={(e) => setConsent(e.target.checked)}
                  />
                  <span>
                    I agree to the Findly Terms of Use and Privacy Policy for campus Lost &amp;
                    Found coordination.
                  </span>
                </label>

                <button className="auth-submit-btn" disabled={busy}>
                  {busy ? (
                    <>
                      <Loader2 size={16} className="spin" /> Creating Account...
                    </>
                  ) : (
                    <>
                      <UserPlus size={15} /> Create Account
                    </>
                  )}
                </button>
              </form>

              <div className="auth-links">
                <span>Already have an account?</span>
                <button
                  type="button"
                  className="auth-text-link accent"
                  onClick={() => {
                    setError("");
                    setNotice("");
                    navigate("/login");
                  }}
                >
                  Back to Login
                </button>
              </div>
            </>
          )}

          {activeMode === "forgot" && (
            <>
              <div className="auth-header">
                <span className="eyebrow">ACCOUNT RECOVERY</span>
                <h2>Forgot Password</h2>
                <p>Enter your registered email and we will send a Supabase password reset link.</p>
              </div>

              <form onSubmit={handleForgotPassword} className="report-form">
                <label>
                  Registered Email Address
                  <div className="input-with-icon">
                    <Mail size={15} />
                    <input
                      required
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="student@campus.edu"
                    />
                  </div>
                </label>
                <button className="auth-submit-btn" disabled={busy}>
                  {busy ? (
                    <>
                      <Loader2 size={16} className="spin" /> Sending Recovery Link...
                    </>
                  ) : (
                    "Send Password Reset Email"
                  )}
                </button>
              </form>

              <div className="auth-links">
                <button
                  type="button"
                  className="auth-text-link"
                  onClick={() => {
                    setError("");
                    setNotice("");
                    navigate("/login");
                  }}
                >
                  Back to Login
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
