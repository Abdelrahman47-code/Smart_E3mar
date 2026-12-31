import { useEffect, useMemo, useState } from "react";
import { Building2, Eye, Layers, Thermometer, Users, Wind, Zap } from "lucide-react";
import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import { useApp } from "@/contexts/AppContext";
import type { BuildingOut, NavPage, SimulationState, VisualizationMode, ZoneLiveState } from "@/types/api";
import { BuildingTwin3D } from "@/components/twin/BuildingTwin3D";
import { ActionButton, EmptyState, Panel, PanelHeader, StatusBadge } from "@/components/ui/Primitives";

export function DigitalTwinPage({
  buildings,
  simState,
  onNavigate,
}: {
  buildings: BuildingOut[];
  simState: SimulationState | null;
  onNavigate?: (page: NavPage) => void;
}) {
  const { t } = useApp();
  const [mode, setMode] = useState<VisualizationMode>("temperature");
  const [selectedFloor, setSelectedFloor] = useState<number | "all">("all");
  const [selectedZoneCode, setSelectedZoneCode] = useState<string | null>(null);
  const [showSensors, setShowSensors] = useState(true);
  const [showLabels, setShowLabels] = useState(true);
  const [showWindows, setShowWindows] = useState(true);
  const [showRoofHVAC, setShowRoofHVAC] = useState(true);
  const [zoneHistory, setZoneHistory] = useState<Array<Record<string, any>>>([]);

  const VIZ_MODES: Array<{ id: VisualizationMode; label: string; icon: React.ReactNode }> = [
    { id: "normal", label: t.twin.modes.normal, icon: <Eye className="h-3.5 w-3.5" /> },
    { id: "temperature", label: t.twin.modes.temperature, icon: <Thermometer className="h-3.5 w-3.5" /> },
    { id: "energy", label: t.twin.modes.energy, icon: <Zap className="h-3.5 w-3.5" /> },
    { id: "occupancy", label: t.twin.modes.occupancy, icon: <Users className="h-3.5 w-3.5" /> },
    { id: "hvac", label: t.twin.modes.hvac, icon: <Wind className="h-3.5 w-3.5" /> },
    { id: "predicted_temp", label: t.twin.modes.predicted_temp, icon: <Layers className="h-3.5 w-3.5" /> },
  ];

  const activeBuilding = useMemo(
    () => buildings.find((b) => b.code === (simState?.building_code || "nexus_hq")) || buildings[0],
    [buildings, simState?.building_code]
  );

  const floorOptions = useMemo<Array<"all" | number>>(
    () => ["all", ...Array.from({ length: activeBuilding?.floors || 3 }, (_, i) => i + 1)],
    [activeBuilding?.floors]
  );

  useEffect(() => {
    setSelectedFloor("all");
    setSelectedZoneCode(null);
  }, [activeBuilding?.code]);

  const zonesLiveMap = useMemo(() => {
    const map: Record<string, ZoneLiveState> = {};
    for (const z of simState?.zones || []) {
      map[z.zone_code] = z;
    }
    return map;
  }, [simState?.zones]);

  const selectedZone = selectedZoneCode ? zonesLiveMap[selectedZoneCode] : null;

  useEffect(() => {
    if (!selectedZoneCode) {
      setZoneHistory([]);
      return;
    }
    api
      .getZoneHistory(selectedZoneCode, 20)
      .then((res) => setZoneHistory(res.history || []))
      .catch(() => setZoneHistory([]));
  }, [selectedZoneCode, simState?.step_index]);

  if (!activeBuilding) {
    return <EmptyState title={t.twin.noBuildingTitle} description={t.twin.noBuildingDesc} />;
  }

  return (
    <div className="flex h-[calc(100vh-8.5rem)] flex-col gap-3">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-borderSubtle bg-panel p-2.5">
        <div className="flex flex-wrap items-center gap-1.5">
          {VIZ_MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => setMode(m.id)}
              className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-sm font-medium transition-colors ${
                mode === m.id
                  ? "border-blue-500 bg-blue-600/15 text-blue-700 dark:bg-blue-600/20 dark:text-blue-300"
                  : "border-borderControl bg-panelElevated text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              {m.icon}
              {m.label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex flex-wrap items-center overflow-hidden rounded-md border border-borderControl bg-panelElevated">
            {floorOptions.map((fl) => (
              <button
                key={String(fl)}
                type="button"
                onClick={() => setSelectedFloor(fl)}
                className={`px-2.5 py-1 text-sm font-medium ${
                  selectedFloor === fl
                    ? "bg-blue-600 text-white"
                    : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
                }`}
              >
                {fl === "all" ? t.twin.allFloors : `${t.twin.floorPrefix}${fl}`}
              </button>
            ))}
          </div>

          <label className="inline-flex cursor-pointer items-center gap-1 text-sm text-slate-700 dark:text-slate-300">
            <input type="checkbox" checked={showSensors} onChange={(e) => setShowSensors(e.target.checked)} className="accent-blue-500" />
            {t.twin.sensors}
          </label>
          <label className="inline-flex cursor-pointer items-center gap-1 text-sm text-slate-700 dark:text-slate-300">
            <input type="checkbox" checked={showLabels} onChange={(e) => setShowLabels(e.target.checked)} className="accent-blue-500" />
            {t.twin.labels}
          </label>
          <label className="inline-flex cursor-pointer items-center gap-1 text-sm text-slate-700 dark:text-slate-300">
            <input type="checkbox" checked={showWindows} onChange={(e) => setShowWindows(e.target.checked)} className="accent-blue-500" />
            {t.twin.windowsDoors}
          </label>
          <label className="inline-flex cursor-pointer items-center gap-1 text-sm text-slate-700 dark:text-slate-300">
            <input type="checkbox" checked={showRoofHVAC} onChange={(e) => setShowRoofHVAC(e.target.checked)} className="accent-blue-500" />
            {t.twin.rooftopHvac}
          </label>
          {onNavigate && (
            <ActionButton variant="success" onClick={() => onNavigate("settings")}>
              <Building2 className="h-4 w-4" /> Create / Layout Building
            </ActionButton>
          )}
        </div>
      </div>

      {/* Main 3D Canvas + Room Information Drawer */}
      <div className="grid min-h-0 flex-1 grid-cols-1 gap-3 lg:grid-cols-12">
        <div className="relative min-h-[420px] lg:col-span-8 xl:col-span-9">
          <BuildingTwin3D
            building={activeBuilding}
            zonesLive={zonesLiveMap}
            mode={mode}
            selectedFloor={selectedFloor}
            selectedZoneCode={selectedZoneCode}
            showSensors={showSensors}
            showLabels={showLabels}
            showWindows={showWindows}
            showRoofHVAC={showRoofHVAC}
            onSelectZone={(code) => setSelectedZoneCode(code || null)}
          />

          {/* Color Legend Overlay */}
          <div className="pointer-events-none absolute end-3 top-3 rounded-md border border-borderSubtle bg-panel/90 px-3 py-2 text-sm text-slate-700 shadow dark:text-slate-300">
            <div className="font-semibold text-slate-900 dark:text-white">
              {mode === "normal" && t.twin.legendNormal}
              {(mode === "temperature" || mode === "predicted_temp") && t.twin.legendThermal}
              {mode === "energy" && t.twin.legendEnergy}
              {mode === "occupancy" && t.twin.legendOccupancy}
              {mode === "hvac" && t.twin.legendHvac}
            </div>
            <div className="mt-1.5 flex flex-wrap items-center gap-3">
              <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-blue-500" /> {t.twin.coolLow}</span>
              <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-emerald-500" /> {t.twin.comfortableEco}</span>
              <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-amber-500" /> {t.twin.warning}</span>
              <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-red-500" /> {t.twin.highCritical}</span>
            </div>
          </div>
        </div>

        {/* Room Information Panel */}
        <Panel
          className="flex flex-col overflow-y-auto lg:col-span-4 xl:col-span-3"
          detail={{
            title: selectedZone ? `${selectedZone.name} (${selectedZone.zone_code})` : t.twin.roomInspector,
            subtitle: selectedZone
              ? `${t.twin.floor} ${selectedZone.floor} · ${selectedZone.zone_type.replace("_", " ")} · comfort: ${selectedZone.comfort_status}`
              : t.twin.roomInspectorSub,
            badge: "3D TWIN",
            metrics: selectedZone
              ? [
                  { label: "Current temp", value: `${selectedZone.current_temp_c.toFixed(1)} °C`, tone: "blue" },
                  { label: "Predicted temp", value: selectedZone.predicted_temp_c !== null ? `${selectedZone.predicted_temp_c.toFixed(1)} °C` : "—", tone: "green" },
                  { label: "Setpoint", value: `${selectedZone.setpoint_c.toFixed(1)} °C`, tone: "amber" },
                  { label: "Energy / step", value: `${selectedZone.energy_kwh.toFixed(3)} kWh`, tone: "green" },
                ]
              : undefined,
            details: selectedZone
              ? [
                  { label: "Occupancy", value: `${selectedZone.occupancy}/${selectedZone.max_occupancy}` },
                  { label: "HVAC", value: `${selectedZone.hvac_mode} (${selectedZone.hvac_power_kw} kW)` },
                  { label: "Waste detected", value: selectedZone.waste_detected ? "Yes" : "No" },
                  { label: "AI recommendation", value: selectedZone.ai_recommendation || t.twin.nominalDeadband },
                ]
              : undefined,
          }}
        >
          {selectedZone ? (
            <div className="space-y-4">
              <div className="flex items-start justify-between gap-2 border-b border-borderSubtle pb-3">
                <div>
                  <div className="text-sm font-mono uppercase text-blue-600 dark:text-blue-400">
                    {selectedZone.zone_code} · {t.twin.floor} {selectedZone.floor}
                  </div>
                  <h3 className="text-base font-semibold text-slate-900 dark:text-white">{selectedZone.name}</h3>
                  <span className="text-sm capitalize text-slate-500 dark:text-slate-400">
                    {selectedZone.zone_type.replace("_", " ")}
                  </span>
                </div>
                <StatusBadge
                  tone={
                    selectedZone.comfort_status === "comfortable"
                      ? "green"
                      : selectedZone.comfort_status === "cool"
                      ? "blue"
                      : selectedZone.comfort_status === "warning"
                      ? "amber"
                      : "red"
                  }
                >
                  {selectedZone.comfort_status}
                </StatusBadge>
              </div>

              <div className="grid grid-cols-2 gap-2.5 text-sm">
                <div className="rounded border border-borderSubtle bg-subpanel p-2.5">
                  <div className="text-slate-500 dark:text-slate-400">{t.twin.currentTemp}</div>
                  <div className="mt-0.5 text-base font-semibold text-slate-900 dark:text-white">
                    {selectedZone.current_temp_c.toFixed(1)} °C
                  </div>
                </div>
                <div className="rounded border border-borderSubtle bg-subpanel p-2.5">
                  <div className="text-slate-500 dark:text-slate-400">{t.twin.predictedTemp}</div>
                  <div className="mt-0.5 text-base font-semibold text-blue-600 dark:text-blue-300">
                    {selectedZone.predicted_temp_c !== null ? `${selectedZone.predicted_temp_c.toFixed(1)} °C` : "—"}
                  </div>
                </div>
                <div className="rounded border border-borderSubtle bg-subpanel p-2.5">
                  <div className="text-slate-500 dark:text-slate-400">{t.twin.occupancy}</div>
                  <div className="mt-0.5 text-base font-semibold text-slate-900 dark:text-white">
                    {selectedZone.occupancy} / {selectedZone.max_occupancy}
                  </div>
                </div>
                <div className="rounded border border-borderSubtle bg-subpanel p-2.5">
                  <div className="text-slate-500 dark:text-slate-400">{t.twin.energyStep}</div>
                  <div className="mt-0.5 text-base font-semibold text-emerald-600 dark:text-emerald-300">
                    {selectedZone.energy_kwh.toFixed(3)} kWh
                  </div>
                </div>
                <div className="rounded border border-borderSubtle bg-subpanel p-2.5">
                  <div className="text-slate-500 dark:text-slate-400">{t.twin.hvacStatus}</div>
                  <div className="mt-0.5 font-semibold uppercase text-slate-800 dark:text-slate-200">
                    {selectedZone.hvac_mode} ({selectedZone.hvac_power_kw} kW)
                  </div>
                </div>
                <div className="rounded border border-borderSubtle bg-subpanel p-2.5">
                  <div className="text-slate-500 dark:text-slate-400">{t.twin.setpoint}</div>
                  <div className="mt-0.5 text-base font-semibold text-amber-600 dark:text-amber-300">
                    {selectedZone.setpoint_c.toFixed(1)} °C
                  </div>
                </div>
              </div>

              <div className="rounded-md border border-blue-500/30 bg-blue-500/10 p-3">
                <div className="text-sm font-semibold uppercase tracking-wide text-blue-700 dark:text-blue-300">
                  {t.twin.aiRec}
                </div>
                <p className="mt-1 text-sm leading-relaxed text-slate-800 dark:text-slate-200">
                  {selectedZone.ai_recommendation || t.twin.nominalDeadband}
                </p>
              </div>

              <div>
                <PanelHeader title={t.twin.recentZoneTemp} subtitle={t.twin.recentZoneSub} />
                <div className="h-36">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={zoneHistory}>
                      <XAxis dataKey="time" stroke="var(--chart-axis)" fontSize={10} />
                      <YAxis domain={["auto", "auto"]} stroke="var(--chart-axis)" fontSize={10} width={32} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "var(--tooltip-bg)",
                          borderColor: "var(--tooltip-border)",
                          color: "var(--tooltip-text)",
                          fontSize: 11,
                        }}
                      />
                      <Line type="monotone" dataKey="temp_c" name="Temp °C" stroke="#10b981" strokeWidth={2} dot={false} />
                      <Line type="monotone" dataKey="setpoint_c" name="Setpoint" stroke="#f59e0b" strokeDasharray="3 3" dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <PanelHeader title={t.twin.roomInspector} subtitle={t.twin.roomInspectorSub} />
              <div className="space-y-1.5">
                <div className="text-sm font-medium text-slate-500 dark:text-slate-400">{t.twin.quickZoneSelect}</div>
                <div className="max-h-96 space-y-1 overflow-y-auto pe-1">
                  {(simState?.zones || []).map((z) => (
                    <button
                      key={z.zone_code}
                      type="button"
                      onClick={() => setSelectedZoneCode(z.zone_code)}
                      className="flex w-full items-center justify-between rounded border border-borderSubtle bg-subpanel px-2.5 py-1.5 text-start text-sm hover:border-blue-500/50"
                    >
                      <span className="truncate font-medium text-slate-800 dark:text-slate-200" title={z.name}>{z.name}</span>
                      <span className="ms-2 shrink-0 font-mono text-slate-500 dark:text-slate-400">
                        {z.current_temp_c.toFixed(1)}°C
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
        </Panel>
      </div>
    </div>
  );
}
