import { MessageSquareText, Settings } from "lucide-react";

import { ComingSoon } from "../components/common/ComingSoon";
import { PageHeader } from "../components/common/PageHeader";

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
