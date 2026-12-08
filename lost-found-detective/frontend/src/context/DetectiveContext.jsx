import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { supabase } from "../config/supabase";
import {
  fetchAdminSession,
  fetchCurrentUser,
  fetchStudentApprovedMatches,
  fetchStudentDashboard,
  loginAdminAccount,
  logoutAdminAccount,
  updateMyProfile,
} from "../services/authService";
import {
  assignAdminUserRole,
  confirmInvestigatorHandover,
  fetchAdminSettings,
  fetchAdminUsers,
  fetchInvestigatorItems,
  fetchInvestigatorOverview,
  fetchInvestigatorReviews,
  fetchNotificationHistory,
  fetchRecoveryAndAudit,
  previewMatchNotifications,
  sendMatchNotifications,
  submitMatchReviewDecision,
  updateInvestigatorItemStatus,
} from "../services/investigatorService";
import { createItemReport, fetchHealth, fetchMyItems } from "../services/itemService";
import { fetchInvestigatorMatches } from "../services/matchService";
import { confirmItemRecovery } from "../services/recoveryService";
import { verifyOwnershipClaim } from "../services/verificationService";
import { createEmptyReportForm } from "../utils/formatters";

const DetectiveContext = createContext(null);
const PENDING_EMAIL_KEY = "findly_pending_verification_email";

const STUDENT_PATH_MAP = {
  "/dashboard": "dashboard",
  "/lost-items": "lost-items",
  "/found-items": "found-items",
  "/report-lost": "report-lost",
  "/report-found": "report-found",
  "/my-matches": "my-matches",
};

const STUDENT_PAGE_TO_PATH = {
  dashboard: "/dashboard",
  "lost-items": "/lost-items",
  "found-items": "/found-items",
  "report-lost": "/report-lost",
  "report-found": "/report-found",
  "my-matches": "/my-matches",
};

function readSessionValue(key) {
  try {
    return sessionStorage.getItem(key) || "";
  } catch {
    return "";
  }
}

function writeSessionValue(key, val) {
  try {
    if (val) sessionStorage.setItem(key, val);
    else sessionStorage.removeItem(key);
  } catch {
    // ignore
  }
}

function parseUrlAuthCallback() {
  const hash = window.location.hash.startsWith("#")
    ? new URLSearchParams(window.location.hash.slice(1))
    : new URLSearchParams();
  const query = new URLSearchParams(window.location.search);
  const errDesc =
    hash.get("error_description") ||
    query.get("error_description") ||
    hash.get("error") ||
    query.get("error") ||
    "";
  const errCode = hash.get("error_code") || query.get("error_code") || "";
  const type = hash.get("type") || query.get("type") || "";
  return { errDesc, errCode, type };
}

export function DetectiveProvider({ children }) {
  const [routePath, setRoutePath] = useState(() => window.location.pathname || "/");
  const [authReady, setAuthReady] = useState(false);
  const [sessionToken, setSessionToken] = useState("");
  const [authUser, setAuthUser] = useState(null);
  const [pendingVerificationEmail, setPendingVerificationEmailState] = useState(() =>
    readSessionValue(PENDING_EMAIL_KEY)
  );
  const [authCallbackError, setAuthCallbackError] = useState("");
  const [recoveryMode, setRecoveryMode] = useState(false);

  const [page, setPageState] = useState("dashboard");
  const [investigatorTab, setInvestigatorTabState] = useState("overview");

  const [myItems, setMyItems] = useState([]);
  const [studentDashboard, setStudentDashboard] = useState(null);
  const [studentMatches, setStudentMatches] = useState([]);

  const [busy, setBusy] = useState(false);
  const [loadingData, setLoadingData] = useState(false);
  const [apiHealth, setApiHealth] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [lostForm, setLostForm] = useState(() => createEmptyReportForm("lost"));
  const [foundForm, setFoundForm] = useState(() => createEmptyReportForm("found"));
  const [lostPreview, setLostPreview] = useState("");
  const [foundPreview, setFoundPreview] = useState("");
  const [lastSubmittedItem, setLastSubmittedItem] = useState(null);

  const [investigatorOverview, setInvestigatorOverview] = useState(null);
  const [investigatorItems, setInvestigatorItems] = useState([]);
  const [investigatorReviews, setInvestigatorReviews] = useState([]);
  const [investigatorNotifications, setInvestigatorNotifications] = useState([]);
  const [investigatorRecovery, setInvestigatorRecovery] = useState(null);
  const [investigatorData, setInvestigatorData] = useState(null);
  const [selectedLost, setSelectedLost] = useState(null);
  const [adminUsers, setAdminUsers] = useState([]);
  const [adminSettings, setAdminSettings] = useState(null);
  const [investigatorBusy, setInvestigatorBusy] = useState(false);
  const [pendingReviewKey, setPendingReviewKey] = useState("");
  const [pendingRoleUserId, setPendingRoleUserId] = useState("");

  const isStaff = authUser?.role === "investigator" || authUser?.role === "admin";
  const isAdmin = authUser?.role === "admin";
  const isUnverifiedStudent =
    Boolean(authUser) && authUser.role === "student" && !authUser.account_verified;

  const navigate = useCallback((nextPath, { replace = false } = {}) => {
    const normalized = nextPath || "/";
    if (window.location.pathname !== normalized) {
      if (replace) {
        window.history.replaceState({}, "", normalized);
      } else {
        window.history.pushState({}, "", normalized);
      }
    }
    setRoutePath(normalized);
  }, []);

  const setPendingVerificationEmail = useCallback((emailVal) => {
    const clean = (emailVal || "").trim();
    setPendingVerificationEmailState(clean);
    writeSessionValue(PENDING_EMAIL_KEY, clean);
  }, []);

  useEffect(() => {
    const onPop = () => {
      setRoutePath(window.location.pathname || "/");
    };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  // Role-based URL routing & access control guard
  useEffect(() => {
    if (!authReady) return;

    if (recoveryMode || routePath === "/reset-password") {
      if (routePath !== "/reset-password" && recoveryMode) {
        navigate("/reset-password", { replace: true });
      }
      return;
    }

    if (!authUser) {
      if (routePath.startsWith("/admin") && routePath !== "/admin/login") {
        navigate("/admin/login", { replace: true });
      } else if (
        ![
          "/login",
          "/register",
          "/forgot-password",
          "/verify-email",
          "/admin/login",
          "/reset-password",
        ].includes(routePath)
      ) {
        navigate("/login", { replace: true });
      }
      return;
    }

    if (isUnverifiedStudent) {
      if (authUser.email && !pendingVerificationEmail) {
        setPendingVerificationEmail(authUser.email);
      }
      if (routePath !== "/verify-email") {
        navigate("/verify-email", { replace: true });
      }
      return;
    }

    if (isStaff) {
      if (routePath !== "/admin/dashboard") {
        navigate("/admin/dashboard", { replace: true });
      }
      return;
    }

    if (routePath.startsWith("/admin")) {
      setError("Access denied: Students cannot access the Administrator Dashboard.");
      setPageState("dashboard");
      navigate("/dashboard", { replace: true });
      return;
    }

    if (
      ["/", "/login", "/register", "/forgot-password", "/verify-email", "/reset-password"].includes(
        routePath
      )
    ) {
      setPageState("dashboard");
      navigate("/dashboard", { replace: true });
    } else if (STUDENT_PATH_MAP[routePath]) {
      setPageState(STUDENT_PATH_MAP[routePath]);
    }
  }, [
    authReady,
    authUser,
    isStaff,
    isUnverifiedStudent,
    routePath,
    recoveryMode,
    pendingVerificationEmail,
    navigate,
    setPendingVerificationEmail,
  ]);

  const setPage = useCallback(
    (nextPage) => {
      if (!authUser) return;
      if (isStaff) {
        navigate("/admin/dashboard");
        return;
      }
      if (isUnverifiedStudent) {
        navigate("/verify-email");
        return;
      }
      if (!STUDENT_PAGE_TO_PATH[nextPage]) {
        setError("Access denied: Investigator Console is restricted to authorized staff.");
        setPageState("dashboard");
        navigate("/dashboard");
        return;
      }
      setPageState(nextPage);
      navigate(STUDENT_PAGE_TO_PATH[nextPage]);
    },
    [authUser, isStaff, isUnverifiedStudent, navigate]
  );

  const setInvestigatorTab = useCallback(
    (nextTab) => {
      if (!isStaff) return;
      if (nextTab === "agents") {
        setInvestigatorTabState("overview");
        return;
      }
      if ((nextTab === "users" || nextTab === "settings") && !isAdmin) {
        setError("Access denied: Administrator privileges are required.");
        return;
      }
      setInvestigatorTabState(nextTab);
    },
    [isStaff, isAdmin]
  );

  const loadStudentWorkspace = useCallback(async (token) => {
    if (!token) return;
    setLoadingData(true);
    try {
      const [mine, dash, matches, health] = await Promise.all([
        fetchMyItems({}, token),
        fetchStudentDashboard(token),
        fetchStudentApprovedMatches(token),
        fetchHealth().catch(() => null),
      ]);
      setMyItems(Array.isArray(mine) ? mine : []);
      setStudentDashboard(dash || null);
      setStudentMatches(Array.isArray(matches) ? matches : []);
      if (health) setApiHealth(health);
      setError("");
    } catch (err) {
      setError(err.message || "Could not load your campus workspace.");
    } finally {
      setLoadingData(false);
    }
  }, []);

  const loadInvestigatorWorkspace = useCallback(async (token = "", role = "investigator") => {
    setInvestigatorBusy(true);
    setLoadingData(true);
    try {
      const tasks = [
        { label: "Overview", run: () => fetchInvestigatorOverview(token), apply: (v) => setInvestigatorOverview(v) },
        { label: "Items", run: () => fetchInvestigatorItems({}, token), apply: (v) => setInvestigatorItems(v || []) },
        { label: "Match Reviews", run: () => fetchInvestigatorReviews(token), apply: (v) => setInvestigatorReviews(v || []) },
        { label: "Notifications", run: () => fetchNotificationHistory(token), apply: (v) => setInvestigatorNotifications(v || []) },
        { label: "Recovery & Audit", run: () => fetchRecoveryAndAudit(token), apply: (v) => setInvestigatorRecovery(v || null) },
        { label: "Health", optional: true, run: () => fetchHealth(), apply: (v) => v && setApiHealth(v) },
      ];
      if (role === "admin") {
        tasks.push(
          { label: "Users", run: () => fetchAdminUsers(token), apply: (v) => setAdminUsers(v || []) },
          { label: "Settings", run: () => fetchAdminSettings(token), apply: (v) => setAdminSettings(v || null) }
        );
      }

      const settled = await Promise.allSettled(tasks.map((t) => t.run()));
      const failures = [];
      settled.forEach((outcome, idx) => {
        const task = tasks[idx];
        if (outcome.status === "fulfilled") {
          task.apply(outcome.value);
        } else if (!task.optional) {
          failures.push(`${task.label}: ${outcome.reason?.message || "request failed"}`);
        }
      });

      if (failures.length > 0) {
        setError(
          failures.length === 1
            ? failures[0]
            : `Some dashboard sections failed to load (${failures.length}): ${failures[0]}`
        );
      } else {
        setError("");
      }
    } catch (err) {
      setError(err.message || "Could not load Administrator Dashboard.");
    } finally {
      setInvestigatorBusy(false);
      setLoadingData(false);
    }
  }, []);

  const hydrateFromSupabaseToken = useCallback(
    async (token, { isRecovery = false } = {}) => {
      if (!token) {
        setSessionToken("");
        setAuthUser(null);
        setAuthReady(true);
        return;
      }
      setSessionToken(token);
      try {
        const me = await fetchCurrentUser(token);
        setAuthUser(me);
        setLostForm(createEmptyReportForm("lost", me));
        setFoundForm(createEmptyReportForm("found", me));

        if (isRecovery) {
          setRecoveryMode(true);
          navigate("/reset-password", { replace: true });
          return;
        }

        if (me.role === "investigator" || me.role === "admin") {
          loadInvestigatorWorkspace(token, me.role);
        } else if (me.account_verified) {
          writeSessionValue(PENDING_EMAIL_KEY, "");
          setPendingVerificationEmailState("");
          loadStudentWorkspace(token);
        }
      } catch (err) {
        // Purge stale/expired Supabase student session silently so it doesn't pollute /admin/login
        if (supabase) {
          await supabase.auth.signOut({ scope: "local" }).catch(() => null);
        }
        setSessionToken("");
        setAuthUser(null);
        if (!window.location.pathname.startsWith("/admin")) {
          setError(err.message || "Your previous session expired. Please sign in again.");
        }
      } finally {
        setAuthReady(true);
      }
    },
    [loadInvestigatorWorkspace, loadStudentWorkspace, navigate]
  );

  // Startup & refresh session check: first validate HttpOnly admin session cookie, then Supabase Auth
  useEffect(() => {
    const cb = parseUrlAuthCallback();
    if (cb.errDesc) {
      setAuthCallbackError(cb.errDesc);
      if (cb.errCode === "otp_expired" || window.location.pathname === "/verify-email") {
        navigate("/verify-email", { replace: true });
      }
    }
    if (cb.type === "recovery") {
      setRecoveryMode(true);
    }

    let active = true;
    (async () => {
      // 1. Validate HttpOnly admin session cookie on backend
      try {
        const adminSess = await fetchAdminSession();
        if (!active) return;
        if (adminSess?.authenticated) {
          setAuthUser({
            authenticated: true,
            role: adminSess.role,
            full_name: adminSess.full_name,
            email: adminSess.email,
            must_change_password: adminSess.must_change_password,
            account_verified: true,
            auth_provider: "admin_cookie",
          });
          setAuthReady(true);
          loadInvestigatorWorkspace("", adminSess.role);
          return;
        }
      } catch {
        // No valid HttpOnly admin cookie; fall through to Supabase Auth student session check
      }

      if (!supabase) {
        if (active) setAuthReady(true);
        return;
      }

      const { data } = await supabase.auth.getSession();
      if (!active) return;
      const tok = data?.session?.access_token || "";
      await hydrateFromSupabaseToken(tok, { isRecovery: cb.type === "recovery" });
    })();

    let sub = null;
    if (supabase) {
      const { data: listener } = supabase.auth.onAuthStateChange((event, session) => {
        if (!active) return;
        if (event === "PASSWORD_RECOVERY") {
          setRecoveryMode(true);
        }
        if (event === "SIGNED_IN" || event === "TOKEN_REFRESHED" || event === "PASSWORD_RECOVERY") {
          const tok = session?.access_token || "";
          if (tok) {
            hydrateFromSupabaseToken(tok, { isRecovery: event === "PASSWORD_RECOVERY" });
          }
        } else if (event === "SIGNED_OUT") {
          setAuthUser((prev) => (prev?.auth_provider === "admin_cookie" ? prev : null));
          setSessionToken("");
        }
      });
      sub = listener?.subscription;
    }

    return () => {
      active = false;
      sub?.unsubscribe();
    };
  }, [hydrateFromSupabaseToken, loadInvestigatorWorkspace, navigate]);

  useEffect(() => {
    return () => {
      if (lostPreview) URL.revokeObjectURL(lostPreview);
      if (foundPreview) URL.revokeObjectURL(foundPreview);
    };
  }, [lostPreview, foundPreview]);

  async function signInAsAdmin({ username, password }) {
    if (busy) return false;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      // Clear any stale student Supabase session before creating admin cookie session
      if (supabase) {
        await supabase.auth.signOut({ scope: "local" }).catch(() => null);
      }

      const loginRes = await loginAdminAccount({ username, password });

      if (loginRes.auth_provider === "supabase" && loginRes.refresh_token && supabase) {
        await supabase.auth.setSession({
          access_token: loginRes.access_token,
          refresh_token: loginRes.refresh_token,
        });
      }

      // Validate the newly established admin session via /auth/admin/session
      const verified = await fetchAdminSession(loginRes.access_token || "");
      setSessionToken(loginRes.access_token || "");
      setAuthUser({
        authenticated: true,
        role: verified.role,
        full_name: verified.full_name,
        email: verified.email,
        must_change_password: verified.must_change_password,
        account_verified: true,
        auth_provider: "admin_cookie",
      });
      setAuthReady(true);
      navigate("/admin/dashboard", { replace: true });
      loadInvestigatorWorkspace(loginRes.access_token || "", verified.role);
      return true;
    } catch (err) {
      setError(err.message || "Administrator login failed.");
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function signOut() {
    const wasStaff = isStaff;
    await logoutAdminAccount().catch(() => null);
    if (supabase) {
      await supabase.auth.signOut().catch(() => null);
    }
    setRecoveryMode(false);
    setSessionToken("");
    setAuthUser(null);
    setMyItems([]);
    setStudentDashboard(null);
    setStudentMatches([]);
    setInvestigatorOverview(null);
    setInvestigatorItems([]);
    setInvestigatorReviews([]);
    setInvestigatorNotifications([]);
    setInvestigatorRecovery(null);
    setInvestigatorData(null);
    setAdminUsers([]);
    setAdminSettings(null);
    setPageState("dashboard");
    setInvestigatorTabState("overview");
    setError("");
    setNotice("Signed out cleanly.");
    navigate(wasStaff ? "/admin/login" : "/login", { replace: true });
  }

  async function saveProfileSettings(profileInput) {
    setBusy(true);
    setError("");
    try {
      const updated = await updateMyProfile(profileInput, sessionToken);
      setAuthUser(updated);
      setNotice("Profile settings updated.");
      return true;
    } catch (err) {
      setError(err.message || "Failed to update profile.");
      return false;
    } finally {
      setBusy(false);
    }
  }

  function openReportPage(type) {
    setError("");
    setNotice("");
    setLastSubmittedItem(null);
    setPage(type === "found" ? "report-found" : "report-lost");
  }

  function handleFileChange(type, file) {
    const previewUrl = file ? URL.createObjectURL(file) : "";
    if (type === "lost") {
      if (lostPreview) URL.revokeObjectURL(lostPreview);
      setLostPreview(previewUrl);
      setLostForm((f) => ({ ...f, image: file || null }));
    } else {
      if (foundPreview) URL.revokeObjectURL(foundPreview);
      setFoundPreview(previewUrl);
      setFoundForm((f) => ({ ...f, image: file || null }));
    }
  }

  async function submitReport(type) {
    const formState = type === "lost" ? lostForm : foundForm;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      if (!formState.image) throw new Error("Please attach an item photo.");
      if (type === "found" && formState.private_clue.trim().length < 3) {
        throw new Error("Please enter a private ownership clue of at least 3 characters.");
      }
      const data = await createItemReport(type, formState, sessionToken, authUser);
      setLastSubmittedItem(data);
      if (type === "lost") {
        setLostForm(createEmptyReportForm("lost", authUser));
        if (lostPreview) URL.revokeObjectURL(lostPreview);
        setLostPreview("");
        setNotice("Lost item report saved to your account.");
      } else {
        setFoundForm(createEmptyReportForm("found", authUser));
        if (foundPreview) URL.revokeObjectURL(foundPreview);
        setFoundPreview("");
        setNotice("Found item report saved with your private clue protected.");
      }
      await loadStudentWorkspace(sessionToken);
      return true;
    } catch (err) {
      setError(err.message || "Submission failed.");
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function verifyStudentClaim({ lostItemId, foundItemId, answer }) {
    setBusy(true);
    setError("");
    try {
      const res = await verifyOwnershipClaim(
        { lostItemId, foundItemId, answer },
        sessionToken
      );
      await loadStudentWorkspace(sessionToken);
      return res;
    } catch (err) {
      setError(err.message || "Ownership verification failed.");
      throw err;
    } finally {
      setBusy(false);
    }
  }

  async function confirmStudentRecovery({ foundItemId, lostItemId }) {
    setBusy(true);
    setError("");
    try {
      const res = await confirmItemRecovery({ foundItemId, lostItemId }, sessionToken);
      setNotice("Item marked as recovered.");
      await loadStudentWorkspace(sessionToken);
      return res;
    } catch (err) {
      setError(err.message || "Could not confirm recovery.");
      throw err;
    } finally {
      setBusy(false);
    }
  }

  async function loadInvestigatorMatches(lostItem) {
    if (!lostItem) return;
    setInvestigatorBusy(true);
    setError("");
    setSelectedLost(lostItem);
    try {
      const data = await fetchInvestigatorMatches(lostItem.id, sessionToken);
      setInvestigatorData(data);
    } catch (err) {
      setError(err.message || "Failed to load investigation diagnostics.");
    } finally {
      setInvestigatorBusy(false);
    }
  }

  async function updateInvestigatorStatus(itemId, workflowStatus) {
    setInvestigatorBusy(true);
    setError("");
    try {
      await updateInvestigatorItemStatus(itemId, workflowStatus, sessionToken);
      setNotice("Report status updated.");
      await loadInvestigatorWorkspace(sessionToken, authUser?.role);
    } catch (err) {
      setError(err.message || "Failed to update status.");
    } finally {
      setInvestigatorBusy(false);
    }
  }

  async function decideMatchReview(lostItemId, foundItemId, decision, notes = "") {
    if (pendingReviewKey) return false;
    const actionKey = `${lostItemId}:${foundItemId}:${decision}`;
    setPendingReviewKey(actionKey);
    setInvestigatorBusy(true);
    setError("");
    try {
      await submitMatchReviewDecision(
        { lost_item_id: lostItemId, found_item_id: foundItemId, decision, notes },
        sessionToken
      );
      const norm = String(decision || "").toLowerCase();
      if (norm === "approved") {
        setNotice("Match approved and made available for ownership verification.");
      } else if (norm === "rejected") {
        setNotice("Match rejected and removed from the review queue. Original reports remain intact.");
      } else {
        setNotice("Match marked as NEEDS_REVIEW.");
      }
      await loadInvestigatorWorkspace(sessionToken, authUser?.role);
      return true;
    } catch (err) {
      setError(err.message || "Could not save review decision.");
      return false;
    } finally {
      setPendingReviewKey("");
      setInvestigatorBusy(false);
    }
  }

  async function previewNotifications(payload) {
    return previewMatchNotifications(payload, sessionToken);
  }

  async function dispatchNotifications(payload) {
    setInvestigatorBusy(true);
    setError("");
    try {
      const res = await sendMatchNotifications(payload, sessionToken);
      await loadInvestigatorWorkspace(sessionToken, authUser?.role);
      return res;
    } catch (err) {
      setError(err.message || "Notification dispatch failed.");
      throw err;
    } finally {
      setInvestigatorBusy(false);
    }
  }

  async function coordinateHandover(foundItemId, lostItemId, handoverNotes = "") {
    setInvestigatorBusy(true);
    setError("");
    try {
      await confirmInvestigatorHandover(
        foundItemId,
        { lost_item_id: lostItemId, handover_notes: handoverNotes },
        sessionToken
      );
      setNotice("Supervised handover confirmed and both items marked recovered.");
      await loadInvestigatorWorkspace(sessionToken, authUser?.role);
    } catch (err) {
      setError(err.message || "Could not confirm handover.");
    } finally {
      setInvestigatorBusy(false);
    }
  }

  async function changeUserRole(userId, role) {
    if (pendingRoleUserId) return false;
    setPendingRoleUserId(userId);
    setInvestigatorBusy(true);
    setError("");
    try {
      await assignAdminUserRole(userId, role, sessionToken);
      setNotice(`Updated user role to ${role}.`);
      await loadInvestigatorWorkspace(sessionToken, authUser?.role);
      return true;
    } catch (err) {
      setError(err.message || "Could not update user role.");
      return false;
    } finally {
      setPendingRoleUserId("");
      setInvestigatorBusy(false);
    }
  }

  const refreshActiveWorkspace = useCallback(() => {
    if (!authUser) return;
    if (isStaff) {
      loadInvestigatorWorkspace(sessionToken, authUser.role);
    } else if (sessionToken) {
      loadStudentWorkspace(sessionToken);
    }
  }, [sessionToken, authUser, isStaff, loadInvestigatorWorkspace, loadStudentWorkspace]);

  const value = {
    routePath,
    navigate,
    authReady,
    sessionToken,
    authUser,
    isStaff,
    isAdmin,
    isUnverifiedStudent,
    pendingVerificationEmail,
    setPendingVerificationEmail,
    authCallbackError,
    setAuthCallbackError,
    recoveryMode,
    setRecoveryMode,
    page,
    setPage,
    investigatorTab,
    setInvestigatorTab,
    myItems,
    studentDashboard,
    studentMatches,
    busy,
    loadingData,
    apiHealth,
    error,
    setError,
    notice,
    setNotice,
    lostForm,
    setLostForm,
    foundForm,
    setFoundForm,
    lostPreview,
    foundPreview,
    lastSubmittedItem,
    investigatorOverview,
    investigatorItems,
    investigatorReviews,
    investigatorNotifications,
    investigatorRecovery,
    investigatorData,
    selectedLost,
    adminUsers,
    adminSettings,
    investigatorBusy,
    pendingReviewKey,
    pendingRoleUserId,
    signInAsAdmin,
    signOut,
    saveProfileSettings,
    openReportPage,
    handleFileChange,
    submitReport,
    verifyStudentClaim,
    confirmStudentRecovery,
    loadInvestigatorMatches,
    updateInvestigatorStatus,
    decideMatchReview,
    previewNotifications,
    dispatchNotifications,
    coordinateHandover,
    changeUserRole,
    refreshActiveWorkspace,
  };

  return <DetectiveContext.Provider value={value}>{children}</DetectiveContext.Provider>;
}

export function useDetective() {
  const ctx = useContext(DetectiveContext);
  if (!ctx) {
    throw new Error("useDetective must be used within a DetectiveProvider");
  }
  return ctx;
}
