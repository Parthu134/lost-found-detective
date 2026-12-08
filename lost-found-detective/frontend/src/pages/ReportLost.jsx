import { ReportForm } from "../components/items/ReportForm";
import { useDetective } from "../context/DetectiveContext";

export function ReportLost() {
  const {
    lostForm,
    setLostForm,
    lostPreview,
    handleFileChange,
    submitReport,
    busy,
    lastSubmittedItem,
    setPage,
  } = useDetective();

  return (
    <ReportForm
      type="lost"
      form={lostForm}
      setForm={setLostForm}
      preview={lostPreview}
      onFileChange={(file) => handleFileChange("lost", file)}
      onSubmit={() => submitReport("lost")}
      busy={busy}
      lastSubmittedItem={lastSubmittedItem}
      onInvestigate={() => setPage("my-matches")}
      onBack={() => setPage("lost-items")}
    />
  );
}
