import { useMemo, useState } from "react";
import { AlertCircle } from "lucide-react";
import { AdminItemsSection } from "../components/investigator/AdminItemsSection";
import { AdminOverviewSection } from "../components/investigator/AdminOverviewSection";
import { AutomatedInvestigationsSection } from "../components/investigator/AutomatedInvestigationsSection";
import { MatchActionModal } from "../components/investigator/MatchActionModal";
import { MatchReviewSection } from "../components/investigator/MatchReviewSection";
import { NotificationComposerModal } from "../components/investigator/NotificationComposerModal";
import { RecoveryHandoverSection } from "../components/investigator/RecoveryHandoverSection";
import { SystemSettingsSection } from "../components/investigator/SystemSettingsSection";
import { UserManagementSection } from "../components/investigator/UserManagementSection";
import { VerificationSection } from "../components/investigator/VerificationSection";
import { useDetective } from "../context/DetectiveContext";

export function InvestigatorConsole() {
  const {
    authUser,
    isAdmin,
    investigatorTab,
    setInvestigatorTab,
    investigatorOverview,
    investigatorItems,
    investigatorReviews,
    investigatorInvestigations,
    investigatorNotifications,
    investigatorRecovery,
    selectedLost,
    setSelectedLost,
    adminUsers,
    adminSettings,
    investigatorBusy,
    pendingReviewKey,
    pendingRoleUserId,
    triggerAutomatedInvestigation,
    decideOwnershipVerification,
    updateInvestigatorStatus,
    decideMatchReview,
    previewNotifications,
    dispatchNotifications,
    coordinateHandover,
    changeUserRole,
  } = useDetective();

  const [composerState, setComposerState] = useState(null);
  const [reviewModalState, setReviewModalState] = useState(null);

  const activeReviews = useMemo(
    () => investigatorReviews.filter((pair) => pair.review_status !== "rejected"),
    [investigatorReviews]
  );

  return (
    <section>
      {authUser?.must_change_password && (
        <div className="alert warn">
          <AlertCircle size={17} />
          <span>
            Development admin credentials are active. Change the administrator password and disable{" "}
            <code>DEV_ADMIN_ENABLED</code> before deploying to production.
          </span>
        </div>
      )}

      {investigatorTab === "overview" && (
        <AdminOverviewSection
          stats={investigatorOverview?.stats}
          activity={investigatorOverview?.recent_activity}
        />
      )}

      {(investigatorTab === "lost" || investigatorTab === "found") && (
        <AdminItemsSection
          itemType={investigatorTab}
          items={investigatorItems}
          busy={investigatorBusy}
          onUpdateStatus={updateInvestigatorStatus}
          onInspectInvestigation={async (item) => {
            setSelectedLost(item);
            await triggerAutomatedInvestigation(item.id);
            setInvestigatorTab("investigation");
          }}
          onOpenReviews={() => setInvestigatorTab("reviews")}
        />
      )}

      {investigatorTab === "investigation" && (
        <AutomatedInvestigationsSection
          items={investigatorItems}
          investigations={investigatorInvestigations}
          selectedLost={selectedLost}
          onSelectLost={setSelectedLost}
          onRerunInvestigation={triggerAutomatedInvestigation}
          onNavigateTab={setInvestigatorTab}
          busy={investigatorBusy}
        />
      )}

      {investigatorTab === "reviews" && (
        <MatchReviewSection
          reviews={activeReviews}
          busy={investigatorBusy}
          pendingReviewKey={pendingReviewKey}
          onApprove={(lostId, foundId) => decideMatchReview(lostId, foundId, "approved")}
          onOpenActionModal={setReviewModalState}
          onOpenComposer={setComposerState}
        />
      )}

      {investigatorTab === "verification" && (
        <VerificationSection
          reviews={activeReviews}
          notifications={investigatorNotifications}
          busy={investigatorBusy}
          onDecideVerification={decideOwnershipVerification}
          onOpenRecovery={() => setInvestigatorTab("recovery")}
        />
      )}

      {investigatorTab === "recovery" && (
        <RecoveryHandoverSection
          recoveryData={investigatorRecovery}
          busy={investigatorBusy}
          onConfirmHandover={coordinateHandover}
        />
      )}

      {investigatorTab === "users" && isAdmin && (
        <UserManagementSection
          users={adminUsers}
          busy={investigatorBusy}
          pendingRoleUserId={pendingRoleUserId}
          onChangeRole={changeUserRole}
        />
      )}

      {investigatorTab === "settings" && isAdmin && (
        <SystemSettingsSection settings={adminSettings} />
      )}

      {composerState && (
        <NotificationComposerModal
          pair={composerState.pair}
          initialChannel={composerState.channel}
          initialTarget={composerState.target}
          onPreview={previewNotifications}
          onSend={dispatchNotifications}
          onClose={() => setComposerState(null)}
          busy={investigatorBusy}
        />
      )}
      {reviewModalState && (
        <MatchActionModal
          state={reviewModalState}
          busy={Boolean(pendingReviewKey) || investigatorBusy}
          onConfirm={({ lostItemId, foundItemId, decision, notes }) =>
            decideMatchReview(lostItemId, foundItemId, decision, notes)
          }
          onClose={() => setReviewModalState(null)}
        />
      )}
    </section>
  );
}
