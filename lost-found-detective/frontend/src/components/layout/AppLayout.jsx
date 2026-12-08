import { useDetective } from "../../context/DetectiveContext";
import { AlertBanner } from "../common/AlertBanner";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";

export function AppLayout({ children }) {
  const { apiHealth, error, setError, notice, setNotice, refreshActiveWorkspace } = useDetective();

  return (
    <div className="app-shell">
      <Sidebar />
      <main className="main">
        <Topbar />
        <AlertBanner variant="warn" message={apiHealth?.warning} />
        <AlertBanner
          variant="error"
          message={error}
          onRetry={refreshActiveWorkspace}
          onDismiss={() => setError("")}
        />
        <AlertBanner variant="success" message={notice} onDismiss={() => setNotice("")} />
        {children}
        <footer>
          <span>FINDLY · CAMPUS LOST &amp; FOUND</span>
          <span>Privacy-Protected Clues · Supervised Campus Handover</span>
        </footer>
      </main>
    </div>
  );
}
