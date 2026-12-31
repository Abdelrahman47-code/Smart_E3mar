import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useApp } from "@/contexts/AppContext";
import { useSimulationSocket } from "@/hooks/useSimulationSocket";
import type { BuildingOut, NavPage } from "@/types/api";
import { Sidebar } from "@/components/layout/Sidebar";
import { SimulationControlBar } from "@/components/simulation/SimulationControlBar";
import { ErrorBanner } from "@/components/ui/Primitives";
import { HomePage } from "@/pages/HomePage";
import { OverviewPage } from "@/pages/OverviewPage";
import { DigitalTwinPage } from "@/pages/DigitalTwinPage";
import { PredictionPage } from "@/pages/PredictionPage";
import { OptimizationPage } from "@/pages/OptimizationPage";
import { MonitoringPage } from "@/pages/MonitoringPage";
import { ExplainabilityPage } from "@/pages/ExplainabilityPage";
import { ExperimentsPage } from "@/pages/ExperimentsPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { SettingsPage } from "@/pages/SettingsPage";

export default function App() {
  const { t } = useApp();
  const [activePage, setActivePage] = useState<NavPage>("home");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [buildings, setBuildings] = useState<BuildingOut[]>([]);
  const { simState, setSimState, connected, error } = useSimulationSocket();

  useEffect(() => {
    api
      .getBuildings()
      .then(setBuildings)
      .catch(() => {
        // handled via socket error banner if backend offline
      });
  }, []);

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-canvas text-slate-900 dark:text-slate-100">
      <Sidebar
        activePage={activePage}
        onSelect={setActivePage}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
      />

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        {activePage !== "home" && (
          <SimulationControlBar
            simState={simState}
            buildings={buildings}
            connected={connected}
            onStateChange={setSimState}
            onNavigate={setActivePage}
          />
        )}

        <main className="flex-1 overflow-y-auto p-5">
          {error && activePage !== "home" && (
            <div className="mb-4">
              <ErrorBanner message={t.topbar.backendError.replace("{err}", error)} />
            </div>
          )}

          {activePage === "home" && (
            <HomePage onNavigate={setActivePage} simState={simState} connected={connected} />
          )}
          {activePage === "overview" && <OverviewPage simState={simState} />}
          {activePage === "twin" && (
            <DigitalTwinPage buildings={buildings} simState={simState} onNavigate={setActivePage} />
          )}
          {activePage === "prediction" && <PredictionPage simState={simState} />}
          {activePage === "optimization" && (
            <OptimizationPage simState={simState} onStateChange={setSimState} />
          )}
          {activePage === "monitoring" && <MonitoringPage simState={simState} />}
          {activePage === "explainability" && <ExplainabilityPage simState={simState} />}
          {activePage === "experiments" && <ExperimentsPage />}
          {activePage === "reports" && <ReportsPage />}
          {activePage === "settings" && (
            <SettingsPage
              simState={simState}
              onStateChange={setSimState}
              buildings={buildings}
              onBuildingsChange={setBuildings}
              onNavigate={setActivePage}
            />
          )}
        </main>
      </div>
    </div>
  );
}
