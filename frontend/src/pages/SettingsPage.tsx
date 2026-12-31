import { useEffect, useState } from "react";
import { Box, Building2, Database, Languages, Moon, Plus, Server, Sliders, Sun, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/contexts/AppContext";
import type { BuildingOut, NavPage, SimulationState } from "@/types/api";
import {
  ActionButton,
  ErrorBanner,
  Panel,
  PanelHeader,
  StatusBadge,
} from "@/components/ui/Primitives";

export function SettingsPage({
  simState,
  onStateChange,
  buildings = [],
  onBuildingsChange,
  onNavigate,
}: {
  simState: SimulationState | null;
  onStateChange: (s: SimulationState) => void;
  buildings?: BuildingOut[];
  onBuildingsChange?: (next: BuildingOut[]) => void;
  onNavigate?: (page: NavPage) => void;
}) {
  const { theme, setTheme, lang, setLang, isRtl, t } = useApp();
  const [health, setHealth] = useState<Record<string, any> | null>(null);
  const [occMult, setOccMult] = useState<number>(1.0);
  const [seed, setSeed] = useState<number>(42);
  const [err, setErr] = useState<string | null>(null);

  // Parametric custom building wizard state
  const [bName, setBName] = useState("Solar Smart Office");
  const [bFloors, setBFloors] = useState(4);
  const [bRooms, setBRooms] = useState(6);
  const [bArea, setBArea] = useState(1400);
  const [bHeight, setBHeight] = useState(3.5);
  const [bUValue, setBUValue] = useState(1.6);
  const [bClimate, setBClimate] = useState("4A Mixed-Humid");
  const [bOccDensity, setBOccDensity] = useState(12);
  const [creating, setCreating] = useState(false);
  const [createdMsg, setCreatedMsg] = useState<string | null>(null);

  const refreshBuildings = async () => {
    const list = await api.getBuildings();
    onBuildingsChange?.(list);
    return list;
  };

  const handleCreateBuilding = async () => {
    setCreating(true);
    setErr(null);
    setCreatedMsg(null);
    try {
      const created = await api.generateBuilding({
        name: bName,
        floors: bFloors,
        rooms_per_floor: bRooms,
        total_area_m2: bArea,
        floor_height: bHeight,
        climate_zone: bClimate,
        glazing_u_value: bUValue,
        occupancy_density_m2_per_person: bOccDensity,
      });
      await refreshBuildings();
      const next = await api.configureSim({ building_code: created.code });
      onStateChange(next);
      setCreatedMsg(`Created "${created.name}" (${created.floors} floors, ${created.zones.length} zones, ${created.total_area_m2} m²) and activated it!`);
    } catch (e: any) {
      setErr(e?.message || "Failed to generate custom building");
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteBuilding = async (code: string) => {
    setErr(null);
    try {
      if (simState?.building_code === code) {
        const next = await api.configureSim({ building_code: "nexus_hq" });
        onStateChange(next);
      }
      await api.deleteBuilding(code);
      await refreshBuildings();
    } catch (e: any) {
      setErr(e?.message || "Failed to delete building");
    }
  };

  const loadHealth = async () => {
    try {
      const h = await api.getHealth();
      setHealth(h);
    } catch (e: any) {
      setErr(e?.message || "Failed to query backend health");
    }
  };

  useEffect(() => {
    loadHealth();
  }, []);

  const switchSimulator = async (simType: "local_rc_demo" | "boptest") => {
    setErr(null);
    try {
      const next = await api.configureSim({ simulator_type: simType });
      onStateChange(next);
    } catch (e: any) {
      setErr(e?.message || "Failed to switch simulator");
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-lg font-semibold text-slate-900 dark:text-white">{t.settings.title}</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">{t.settings.subtitle}</p>
      </div>

      {err && <ErrorBanner message={err} />}

      {/* Appearance & Language Panel */}
      <Panel
        detail={{
          title: t.settings.appearanceTitle,
          subtitle: t.settings.appearanceSub,
          badge: "APPEARANCE",
          metrics: [
            { label: "Theme", value: theme, tone: "blue" },
            { label: "Language", value: lang.toUpperCase(), tone: "green" },
            { label: "Layout", value: isRtl ? "RTL" : "LTR", tone: "slate" },
          ],
        }}
      >
        <PanelHeader
          title={t.settings.appearanceTitle}
          subtitle={t.settings.appearanceSub}
          action={<Languages className="h-4 w-4 text-blue-500" />}
        />
        <div className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-2">
          <div className="rounded border border-borderSubtle bg-subpanel p-3.5">
            <div className="mb-2 font-medium text-slate-700 dark:text-slate-300">{t.settings.themeLabel}</div>
            <div className="flex gap-2">
              <ActionButton
                variant={theme === "dark" ? "primary" : "secondary"}
                onClick={() => setTheme("dark")}
              >
                <Moon className="h-3.5 w-3.5" /> {t.settings.dark}
              </ActionButton>
              <ActionButton
                variant={theme === "light" ? "primary" : "secondary"}
                onClick={() => setTheme("light")}
              >
                <Sun className="h-3.5 w-3.5" /> {t.settings.light}
              </ActionButton>
            </div>
          </div>

          <div className="rounded border border-borderSubtle bg-subpanel p-3.5">
            <div className="mb-2 font-medium text-slate-700 dark:text-slate-300">{t.settings.langLabel}</div>
            <div className="flex gap-2">
              <ActionButton
                variant={lang === "en" ? "primary" : "secondary"}
                onClick={() => setLang("en")}
              >
                {t.settings.english}
              </ActionButton>
              <ActionButton
                variant={lang === "ar" ? "primary" : "secondary"}
                onClick={() => setLang("ar")}
              >
                {t.settings.arabic}
              </ActionButton>
            </div>
          </div>
        </div>
      </Panel>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Panel
          detail={{
            title: t.settings.simEngineTitle,
            subtitle: t.settings.simEngineSub,
            badge: "SIM ENGINE",
            metrics: [
              { label: "Occupancy multiplier", value: `${occMult.toFixed(2)}×`, tone: "blue" },
              { label: "Random seed", value: String(seed), tone: "green" },
            ],
            details: [{ label: "Health", value: health ? JSON.stringify(health).slice(0, 300) : "Checking..." }],
          }}
        >
          <PanelHeader
            title={t.settings.simEngineTitle}
            subtitle={t.settings.simEngineSub}
            action={<Server className="h-4 w-4 text-blue-500 dark:text-blue-400" />}
          />
          <div className="space-y-3 text-sm">
            <div className="rounded border border-borderSubtle bg-subpanel p-3">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-900 dark:text-white">{t.settings.localTitle}</span>
                <StatusBadge tone="green">{t.settings.available}</StatusBadge>
              </div>
              <p className="mt-1 text-slate-600 dark:text-slate-400">{t.settings.localDesc}</p>
              <ActionButton
                variant={simState?.simulator_type === "local_rc_demo" ? "primary" : "secondary"}
                onClick={() => switchSimulator("local_rc_demo")}
                className="mt-2.5"
              >
                {t.settings.useLocal}
              </ActionButton>
            </div>

            <div className="rounded border border-borderSubtle bg-subpanel p-3">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-900 dark:text-white">{t.settings.boptestTitle}</span>
                <StatusBadge tone={health?.simulators?.boptest?.available ? "green" : "amber"}>
                  {health?.simulators?.boptest?.available ? t.settings.connected : t.settings.offline}
                </StatusBadge>
              </div>
              <p className="mt-1 text-slate-600 dark:text-slate-400">
                Endpoint:{" "}
                <span className="font-mono text-slate-800 dark:text-slate-300">
                  {health?.simulators?.boptest?.details?.url || "http://127.0.0.1:5000"}
                </span>
                {" · "}Testcase:{" "}
                <span className="font-mono text-slate-800 dark:text-slate-300">
                  {health?.simulators?.boptest?.details?.testcase || "bestest_hydronic_heat_pump"}
                </span>
              </p>
              <div className="mt-2.5 flex gap-2">
                <ActionButton
                  variant={simState?.simulator_type === "boptest" ? "primary" : "secondary"}
                  disabled={!health?.simulators?.boptest?.available}
                  onClick={() => switchSimulator("boptest")}
                >
                  {t.settings.useBoptest}
                </ActionButton>
                <ActionButton variant="secondary" onClick={loadHealth}>
                  {t.settings.recheckBoptest}
                </ActionButton>
              </div>
            </div>
          </div>
        </Panel>

        <Panel
          detail={{
            title: t.settings.runtimeTitle,
            subtitle: t.settings.runtimeSub,
            badge: "RUNTIME",
            metrics: [
              { label: "Active building", value: simState?.building_code || "-", tone: "blue" },
              { label: "Registered buildings", value: String(buildings?.length ?? 0), tone: "green" },
              { label: "Simulation step", value: String(simState?.step_index ?? 0), tone: "amber" },
            ],
          }}
        >
          <PanelHeader
            title={t.settings.runtimeTitle}
            subtitle={t.settings.runtimeSub}
            action={<Database className="h-4 w-4 text-emerald-500 dark:text-emerald-400" />}
          />
          <div className="space-y-4 text-sm">
            <div className="flex items-center justify-between rounded border border-borderSubtle bg-subpanel px-3 py-2.5">
              <span className="text-slate-600 dark:text-slate-400">{t.settings.dbBackend}</span>
              <StatusBadge tone="blue">{String(health?.database_mode || "sqlite").toUpperCase()}</StatusBadge>
            </div>

            <div>
              <label className="block font-medium text-slate-700 dark:text-slate-300">
                {t.settings.occScale}: {occMult.toFixed(2)}x
              </label>
              <div className="mt-1.5 flex items-center gap-3">
                <input
                  type="range"
                  min={0.1}
                  max={2.0}
                  step={0.1}
                  value={occMult}
                  onChange={(e) => setOccMult(Number(e.target.value))}
                  className="w-full accent-blue-500"
                />
                <ActionButton
                  variant="secondary"
                  onClick={() => api.configureSim({ occupancy_multiplier: occMult }).then(onStateChange)}
                >
                  <Sliders className="h-3.5 w-3.5" /> {t.settings.apply}
                </ActionButton>
              </div>
            </div>

            <div>
              <label className="block font-medium text-slate-700 dark:text-slate-300">
                {t.settings.simSeed}
              </label>
              <div className="mt-1.5 flex items-center gap-2">
                <input
                  type="number"
                  value={seed}
                  onChange={(e) => setSeed(Number(e.target.value))}
                  className="w-32 rounded-md border border-borderControl bg-panelElevated px-3 py-2 text-sm text-slate-800 dark:text-slate-200"
                />
                <ActionButton
                  variant="secondary"
                  onClick={() => api.configureSim({ seed }).then(onStateChange)}
                >
                  {t.settings.applySeed}
                </ActionButton>
              </div>
            </div>
          </div>
        </Panel>
      </div>

      {/* Parametric 3D Building Generator */}
      <Panel
        className="border-emerald-300/70 ring-1 ring-emerald-400/20 dark:border-emerald-700/50"
        detail={{
          title: "Parametric 3D Building Generator",
          subtitle: "Current building configuration",
          badge: "3D BUILDER",
          metrics: [
            { label: "Name", value: bName || "-", tone: "blue" },
            { label: "Floors × rooms", value: `${bFloors} × ${bRooms} = ${bFloors * bRooms} zones`, tone: "green" },
            { label: "Total area", value: `${bArea} m²`, tone: "amber" },
            { label: "Floor height", value: `${bHeight} m`, tone: "slate" },
          ],
          details: [
            { label: "Climate zone", value: bClimate },
            { label: "Glazing U-value", value: `${bUValue} W/m²·K` },
            { label: "Occupancy density", value: `${bOccDensity} m²/person` },
            { label: "Generated assets", value: "3D geometry · zone sensors · RC thermal parameters" },
          ],
          notes: createdMsg ? [createdMsg] : undefined,
        }}
      >
        <PanelHeader
          title="Parametric 3D Building Generator"
          subtitle="Create a custom multi-floor building with controllable floors, rooms, area, insulation, and climate zone — automatically generates 3D geometry, sensors, and RC thermal parameters."
          action={<Building2 className="h-4 w-4 text-emerald-500" />}
        />

        <div className="grid grid-cols-1 gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
          <div className="sm:col-span-2">
            <label className="block font-medium text-slate-600 dark:text-slate-400">Building Name</label>
            <input value={bName} onChange={(e) => setBName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-borderControl bg-panelElevated px-3 py-2 text-sm text-slate-800 dark:text-slate-200" />
          </div>
          <div className="sm:col-span-2">
            <label className="block font-medium text-slate-600 dark:text-slate-400">Climate Zone</label>
            <select value={bClimate} onChange={(e) => setBClimate(e.target.value)}
              className="mt-1 w-full rounded-lg border border-borderControl bg-panelElevated px-3 py-2 text-sm text-slate-800 dark:text-slate-200">
              <option value="1A Very Hot-Humid">1A Very Hot-Humid</option>
              <option value="2B Hot-Dry">2B Hot-Dry (Cairo / Riyadh)</option>
              <option value="3A Warm-Humid">3A Warm-Humid</option>
              <option value="4A Mixed-Humid">4A Mixed-Humid</option>
              <option value="5A Cool-Humid">5A Cool-Humid</option>
              <option value="6A Cold-Humid">6A Cold-Humid</option>
            </select>
          </div>
          <div>
            <label className="block font-medium text-slate-600 dark:text-slate-400">Floors (1–10): {bFloors}</label>
            <input type="range" min={1} max={10} value={bFloors} onChange={(e) => setBFloors(Number(e.target.value))} className="mt-2 w-full accent-emerald-500" />
          </div>
          <div>
            <label className="block font-medium text-slate-600 dark:text-slate-400">Rooms / Floor (2–12): {bRooms}</label>
            <input type="range" min={2} max={12} value={bRooms} onChange={(e) => setBRooms(Number(e.target.value))} className="mt-2 w-full accent-emerald-500" />
          </div>
          <div>
            <label className="block font-medium text-slate-600 dark:text-slate-400">Total Area (m²)</label>
            <input type="number" min={80} max={50000} value={bArea} onChange={(e) => setBArea(Number(e.target.value))}
              className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-3 py-2 text-slate-800 dark:text-slate-200" />
          </div>
          <div>
            <label className="block font-medium text-slate-600 dark:text-slate-400">Floor Height (m)</label>
            <input type="number" step={0.1} min={2.8} max={6.0} value={bHeight} onChange={(e) => setBHeight(Number(e.target.value))}
              className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-3 py-2 text-slate-800 dark:text-slate-200" />
          </div>
          <div>
            <label className="block font-medium text-slate-600 dark:text-slate-400">Glazing U-Value (W/m²K): {bUValue}</label>
            <input type="range" step={0.1} min={0.8} max={4.5} value={bUValue} onChange={(e) => setBUValue(Number(e.target.value))} className="mt-2 w-full accent-blue-500" />
          </div>
          <div>
            <label className="block font-medium text-slate-600 dark:text-slate-400">Occupancy Density (m²/person)</label>
            <input type="number" min={4} max={50} value={bOccDensity} onChange={(e) => setBOccDensity(Number(e.target.value))}
              className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-3 py-2 text-slate-800 dark:text-slate-200" />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <ActionButton onClick={handleCreateBuilding} disabled={creating || bName.trim().length < 2}>
            <Plus className="h-4 w-4" />
            {creating ? "Generating 3D Building..." : "Generate & Activate Building"}
          </ActionButton>
          {createdMsg && onNavigate && (
            <ActionButton variant="secondary" onClick={() => onNavigate("twin")}>
              <Box className="h-4 w-4" /> Open in 3D Digital Twin
            </ActionButton>
          )}
        </div>

        {createdMsg && (
          <div className="mt-3 rounded-md border border-emerald-300 bg-emerald-50 px-3 py-2 text-sm text-emerald-800 dark:border-emerald-800/60 dark:bg-emerald-950/30 dark:text-emerald-200">
            {createdMsg}
          </div>
        )}

        {/* Saved Buildings Table */}
        <div className="mt-4 overflow-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-100 text-slate-600 dark:bg-slate-900/70 dark:text-slate-400">
              <tr>
                <th className="px-3 py-2">Name</th>
                <th className="px-3 py-2">Floors</th>
                <th className="px-3 py-2">Zones</th>
                <th className="px-3 py-2">Area (m²)</th>
                <th className="px-3 py-2">Climate</th>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">Actions</th>
              </tr>
            </thead>
            <tbody>
              {buildings.map((b) => {
                const isCustom = Boolean(b.config_json?.is_custom);
                const isActive = simState?.building_code === b.code;
                return (
                  <tr key={b.code} className="border-t border-slate-200 dark:border-slate-800">
                    <td className="px-3 py-2 font-medium text-slate-900 dark:text-white">{b.name}</td>
                    <td className="px-3 py-2 font-mono">{b.floors}</td>
                    <td className="px-3 py-2 font-mono">{b.zones.length}</td>
                    <td className="px-3 py-2 font-mono">{b.total_area_m2}</td>
                    <td className="px-3 py-2">{b.climate_zone}</td>
                    <td className="px-3 py-2">
                      <StatusBadge tone={isCustom ? "blue" : "green"}>{isCustom ? "custom" : "benchmark"}</StatusBadge>
                    </td>
                    <td className="px-3 py-2">
                      <div className="flex items-center gap-2">
                        <ActionButton
                          variant={isActive ? "primary" : "secondary"}
                          onClick={async () => {
                            const next = await api.configureSim({ building_code: b.code });
                            onStateChange(next);
                          }}
                        >
                          {isActive ? "Active" : "Activate"}
                        </ActionButton>
                        {isCustom && (
                          <button
                            type="button"
                            onClick={() => handleDeleteBuilding(b.code)}
                            className="rounded border border-red-300 px-2 py-1 text-red-600 hover:bg-red-50 dark:border-red-800 dark:text-red-400 dark:hover:bg-red-950/30"
                            title="Delete custom building"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
}
