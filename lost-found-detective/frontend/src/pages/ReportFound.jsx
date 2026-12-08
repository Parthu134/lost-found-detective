import { ReportForm } from "../components/items/ReportForm";
import { useDetective } from "../context/DetectiveContext";

export function ReportFound() {
  const {
    foundForm,
    setFoundForm,
    foundPreview,
    handleFileChange,
    submitReport,
    busy,
    lastSubmittedItem,
    setPage,
  } = useDetective();

  return (
    <ReportForm
      type="found"
      form={foundForm}
      setForm={setFoundForm}
      preview={foundPreview}
      onFileChange={(file) => handleFileChange("found", file)}
      onSubmit={() => submitReport("found")}
      busy={busy}
      lastSubmittedItem={lastSubmittedItem}
      onInvestigate={() => setPage("found-items")}
      onBack={() => setPage("found-items")}
    />
  );
}
