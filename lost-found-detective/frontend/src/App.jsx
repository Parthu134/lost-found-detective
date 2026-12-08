import { Loader2 } from "lucide-react";
import { AppLayout } from "./components/layout/AppLayout";
import { DetectiveProvider, useDetective } from "./context/DetectiveContext";
import { AdminLoginPage } from "./pages/AdminLoginPage";
import { AuthPage } from "./pages/AuthPage";
import { Dashboard } from "./pages/Dashboard";
import { FoundItems } from "./pages/FoundItems";
import { InvestigatorConsole } from "./pages/InvestigatorConsole";
import { LostItems } from "./pages/LostItems";
import { ReportFound } from "./pages/ReportFound";
import { ReportLost } from "./pages/ReportLost";
import { ResetPasswordPage } from "./pages/ResetPasswordPage";
import { StudentMatches } from "./pages/StudentMatches";
import { VerifyEmailPage } from "./pages/VerifyEmailPage";

function RootRouter() {
  const {
    authReady,
    authUser,
    isStaff,
    isUnverifiedStudent,
    page,
    routePath,
    recoveryMode,
  } = useDetective();

  if (!authReady) {
    return (
      <div className="auth-loading">
        <Loader2 size={28} className="spin" />
        <span>Verifying session...</span>
      </div>
    );
  }

  if (recoveryMode || routePath === "/reset-password") {
    return <ResetPasswordPage />;
  }

  if (routePath === "/verify-email" || isUnverifiedStudent) {
    return <VerifyEmailPage />;
  }

  if (!authUser) {
    if (routePath === "/admin/login") {
      return <AdminLoginPage />;
    }
    return <AuthPage />;
  }

  if (isStaff) {
    return (
      <AppLayout>
        <InvestigatorConsole />
      </AppLayout>
    );
  }

  const renderStudentPage = () => {
    switch (page) {
      case "lost-items":
        return <LostItems />;
      case "found-items":
        return <FoundItems />;
      case "report-lost":
        return <ReportLost />;
      case "report-found":
        return <ReportFound />;
      case "my-matches":
        return <StudentMatches />;
      case "dashboard":
      default:
        return <Dashboard />;
    }
  };

  return <AppLayout>{renderStudentPage()}</AppLayout>;
}

export default function App() {
  return (
    <DetectiveProvider>
      <RootRouter />
    </DetectiveProvider>
  );
}
