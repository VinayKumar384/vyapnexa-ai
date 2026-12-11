import { MessageSquareText, Settings, ShieldCheck, Upload } from "lucide-react";

import { ComingSoon } from "../components/common/ComingSoon";
import { PageHeader } from "../components/common/PageHeader";

export function UploadPage() {
  return (
    <>
      <PageHeader title="Upload data" description="Bring in sales and inventory spreadsheets." />
      <ComingSoon
        icon={Upload}
        phase="Phase 2"
        points={[
          "Upload CSV or Excel files from laptop or phone",
          "Original file stored untouched with a checksum",
          "Columns mapped and validated before anything is used",
        ]}
      />
    </>
  );
}

export function DataQualityPage() {
  return (
    <>
      <PageHeader title="Data quality" description="See exactly how your data was cleaned." />
      <ComingSoon
        icon={ShieldCheck}
        phase="Phase 2"
        points={[
          "Rows in, rows kept and rows rejected, with reasons",
          "Duplicate and missing-value detection",
          "A quality score from 0 to 100 for every upload",
        ]}
      />
    </>
  );
}

export function AssistantPage() {
  return (
    <>
      <PageHeader
        title="AI assistant"
        description="Ask questions in plain language. Every number comes from your data."
      />
      <ComingSoon
        icon={MessageSquareText}
        phase="Phase 4"
        points={[
          "Answers computed by tested metric tools, explained by AI",
          "A “Show your work” panel on every answer",
          "Works with a local model or a free cloud model",
        ]}
      />
    </>
  );
}

export function SettingsPage() {
  return (
    <>
      <PageHeader title="Settings" description="Workspace and preferences." />
      <ComingSoon
        icon={Settings}
        phase="Phase 2"
        points={["Business workspace details", "Currency and number format (lakh / crore)"]}
      />
    </>
  );
}
