import { Settings } from "lucide-react";

import { ComingSoon } from "../components/common/ComingSoon";
import { PageHeader } from "../components/common/PageHeader";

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
