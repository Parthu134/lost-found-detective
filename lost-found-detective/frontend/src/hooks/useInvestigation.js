import { useDetective } from "../context/DetectiveContext";

export function useInvestigation() {
  const {
    busy,
    searchingMatches,
    investigationStage,
    setInvestigationStage,
    selectedLost,
    investigation,
    selectedMatch,
    answer,
    setAnswer,
    verification,
    recoveryReceipt,
    runInvestigation,
    openMatchExplanation,
    submitVerification,
    confirmRecovery,
    returnToDashboardFromWorkflow,
    setPage,
  } = useDetective();

  return {
    busy,
    searchingMatches,
    investigationStage,
    setInvestigationStage,
    selectedLost,
    investigation,
    selectedMatch,
    answer,
    setAnswer,
    verification,
    recoveryReceipt,
    runInvestigation,
    openMatchExplanation,
    submitVerification,
    confirmRecovery,
    returnToDashboardFromWorkflow,
    setPage,
  };
}
