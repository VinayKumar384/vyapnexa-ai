import { Route, Routes } from "react-router-dom";

import { AppLayout } from "./components/layout/AppLayout";
import { DashboardPage } from "./features/dashboard/DashboardPage";
import { DataQualityPage } from "./features/data-quality/DataQualityPage";
import { UploadPage } from "./features/datasets/UploadPage";
import { AssistantPage } from "./features/assistant/AssistantPage";
import { SettingsPage } from "./features/placeholders";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<DashboardPage />} />
        <Route path="upload" element={<UploadPage />} />
        <Route path="data-quality" element={<DataQualityPage />} />
        <Route path="data-quality/:runId" element={<DataQualityPage />} />
        <Route path="assistant" element={<AssistantPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  );
}
