import { Building2, Pause, Play, RotateCcw, StepForward, Wifi, WifiOff } from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/contexts/AppContext";
import type { BuildingOut, NavPage, SimulationState } from "@/types/api";
import { ActionButton, StatusBadge } from "@/components/ui/Primitives";

export function SimulationControlBar({
  simState,
  buildings,
  connected,
  onStateChange,
  onNavigate,
}: {
  simState: SimulationState | null;
  buildings: BuildingOut[];
  connected: boolean;
  onStateChange: (s: SimulationState) => void;
  onNavigate?: (page: NavPage) => void;
}) {
  const { t } = useApp();

  const SCENARIOS = [
    { value: "normal_weather", label: t.scenarios.normal_weather },
    { value: "hot_weather", label: t.scenarios.hot_weather },
    { value: "cold_weather", label: t.scenarios.cold_weather },
    { value: "high_occupancy", label: t.scenarios.high_occupancy },
    { value: "low_occupancy", label: t.scenarios.low_occupancy },
    { value: "unexpected_temp_change", label: t.scenarios.unexpected_temp_change },
    { value: "high_energy_demand", label: t.scenarios.high_energy_demand },
  ];

  const CONTROLLERS = [
    { value: "mpc", label: t.controllers.mpc },
    { value: "rl_ppo", label: t.controllers.rl_ppo },
    { value: "rule_based", label: t.controllers.rule_based },
    { value: "manual", label: t.controllers.manual },
  ];

  const runAction = async (fn: () => Promise<SimulationState>) => {
    try {
      const next = await fn();
      onStateChange(next);
    } catch {
      // handled in parent if needed
    }
  };

  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-borderSubtle bg-sidebar px-5 py-2.5">
      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge tone={connected ? "green" : "red"}>
          {connected ? <Wifi className="h-3 w-3" /> : <WifiOff className="h-3 w-3" />}
          {connected ? t.topbar.liveWs : t.topbar.reconnecting}
        </StatusBadge>

        <StatusBadge tone={simState?.status === "running" ? "blue" : "amber"}>
          {simState?.status === "running" ? t.topbar.simRunning : t.topbar.simPaused} · {t.topbar.step}{" "}
          {simState?.step_index ?? 0}
        </StatusBadge>

        {simState && <StatusBadge tone="slate">{simState.data_source_label}</StatusBadge>}

        {simState && (
          <span className="text-sm text-slate-500 dark:text-slate-400">
            {t.topbar.simClock}:{" "}
            <span className="font-mono text-slate-800 dark:text-slate-200">
              {simState.sim_time_iso.slice(0, 16).replace("T", " ")}
            </span>
            {" · "}
            {t.topbar.out}:{" "}
            <span className="font-mono text-slate-800 dark:text-slate-200">
              {simState.outdoor_temp_c}°C
            </span>
            {" · "}
            {t.topbar.tariff}:{" "}
            <span className="font-mono text-slate-800 dark:text-slate-200">
              ${simState.electricity_price_per_kwh}/kWh
            </span>
          </span>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <select
          aria-label="Select building"
          value={simState?.building_code || "nexus_hq"}
          onChange={(e) => runAction(() => api.configureSim({ building_code: e.target.value }))}
          className="rounded-md border border-borderControl bg-panelElevated px-3 py-2 text-sm text-slate-800 focus:border-blue-500 focus:outline-none dark:text-slate-200"
        >
          {buildings.map((b) => (
            <option key={b.code} value={b.code}>
              {b.name}
            </option>
          ))}
        </select>

        <select
          aria-label="Select scenario"
          value={simState?.scenario || "normal_weather"}
          onChange={(e) => runAction(() => api.configureSim({ scenario: e.target.value }))}
          className="rounded-md border border-borderControl bg-panelElevated px-3 py-2 text-sm text-slate-800 focus:border-blue-500 focus:outline-none dark:text-slate-200"
        >
          {SCENARIOS.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>

        <select
          aria-label="Select controller"
          value={simState?.controller_type || "mpc"}
          onChange={(e) => runAction(() => api.configureSim({ controller_type: e.target.value }))}
          className="rounded-md border border-borderControl bg-panelElevated px-3 py-2 text-sm text-slate-800 focus:border-blue-500 focus:outline-none dark:text-slate-200"
        >
          {CONTROLLERS.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>

        <div className="flex items-center overflow-hidden rounded-md border border-borderControl bg-panelElevated">
          {[1, 5, 10].map((spd) => (
            <button
              key={spd}
              type="button"
              onClick={() => runAction(() => api.configureSim({ speed: spd }))}
              className={`px-2 py-1 text-sm font-medium ${
                simState?.speed === spd
                  ? "bg-blue-600 text-white"
                  : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              {spd}x
            </button>
          ))}
        </div>

        {simState?.status === "running" ? (
          <ActionButton variant="secondary" onClick={() => runAction(api.pauseSim)}>
            <Pause className="h-3.5 w-3.5" /> {t.topbar.pause}
          </ActionButton>
        ) : (
          <ActionButton variant="primary" onClick={() => runAction(api.startSim)}>
            <Play className="h-3.5 w-3.5" /> {t.topbar.start}
          </ActionButton>
        )}

        <ActionButton variant="secondary" onClick={() => runAction(api.stepSim)}>
          <StepForward className="h-3.5 w-3.5" /> {t.topbar.stepBtn}
        </ActionButton>

        <ActionButton variant="secondary" onClick={() => runAction(api.resetSim)}>
          <RotateCcw className="h-3.5 w-3.5" /> {t.topbar.reset}
        </ActionButton>

        {onNavigate && (
          <ActionButton variant="success" onClick={() => onNavigate("settings")}>
            <Building2 className="h-4 w-4" /> Create / Layout Building
          </ActionButton>
        )}
      </div>
    </header>
  );
}
