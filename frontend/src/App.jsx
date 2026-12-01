import React, { Suspense, lazy, useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { AppShell } from "./layouts/AppShell";
import { resqApi } from "./services/api";

const OverviewPage = lazy(() => import("./pages/OverviewPage"));
const MapPage = lazy(() => import("./pages/MapPage"));
const UploadPage = lazy(() => import("./pages/UploadPage"));
const DetectPage = lazy(() => import("./pages/DetectPage"));
const FloodPage = lazy(() => import("./pages/FloodPage"));
const DamagePage = lazy(() => import("./pages/DamagePage"));
const NavicPage = lazy(() => import("./pages/NavicPage"));
const AgentsPage = lazy(() => import("./pages/AgentsPage"));
const ResponsePage = lazy(() => import("./pages/ResponsePage"));
const ReportsPage = lazy(() => import("./pages/ReportsPage"));
const ModelsPage = lazy(() => import("./pages/ModelsPage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));

function LoadingFallback() {
  return (
    <div className="p-6 text-sm text-[#546E7A]" role="status" aria-live="polite">
      Loading RESQ-AI module...
    </div>
  );
}

export default function App() {
  const [zones, setZones] = useState([]);
  const [selectedZone, setSelectedZone] = useState("");
  const [navicStatus, setNavicStatus] = useState(null);
  const [health, setHealth] = useState(null);
  const [latestAnalysis, setLatestAnalysis] = useState(null);
  const [backendError, setBackendError] = useState("");

  const refreshGlobal = useCallback(async () => {
    try {
      setBackendError("");
      const [h, z, n] = await Promise.all([
        resqApi.health(),
        resqApi.cmaZones(),
        resqApi.navicStatus(),
      ]);
      setHealth(h);
      setZones(z.zones || []);
      setNavicStatus(n);
    } catch (err) {
      setBackendError(err?.message || "Cannot connect to RESQ-AI FastAPI backend.");
    }
  }, []);

  useEffect(() => {
    refreshGlobal();
  }, [refreshGlobal]);

  return (
    <BrowserRouter basename={import.meta.env.BASE_URL} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <ErrorBoundary>
        <AppShell
          zones={zones}
          selectedZone={selectedZone}
          onSelectZone={setSelectedZone}
          navicStatus={navicStatus}
          backendError={backendError}
          onRetryBackend={refreshGlobal}
        >
          <Suspense fallback={<LoadingFallback />}>
            <Routes>
              <Route
                path="/"
                element={
                  <OverviewPage
                    selectedZone={selectedZone}
                    navicStatus={navicStatus}
                    onRefreshGlobal={refreshGlobal}
                  />
                }
              />
              <Route
                path="/map"
                element={
                  <MapPage
                    zones={zones}
                    selectedZone={selectedZone}
                    onSelectZone={setSelectedZone}
                    navicStatus={navicStatus}
                  />
                }
              />
              <Route path="/upload" element={<UploadPage zones={zones} selectedZone={selectedZone} />} />
              <Route path="/detect" element={<DetectPage />} />
              <Route path="/flood" element={<FloodPage selectedZone={selectedZone} />} />
              <Route path="/damage" element={<DamagePage selectedZone={selectedZone} />} />
              <Route
                path="/navic"
                element={<NavicPage navicStatus={navicStatus} onRefreshNavic={refreshGlobal} />}
              />
              <Route
                path="/agents"
                element={<AgentsPage selectedZone={selectedZone} onLatestAnalysis={setLatestAnalysis} />}
              />
              <Route
                path="/response"
                element={<ResponsePage selectedZone={selectedZone} latestAnalysis={latestAnalysis} />}
              />
              <Route path="/reports" element={<ReportsPage selectedZone={selectedZone} />} />
              <Route path="/models" element={<ModelsPage />} />
              <Route path="/settings" element={<SettingsPage health={health} />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </AppShell>
      </ErrorBoundary>
    </BrowserRouter>
  );
}
