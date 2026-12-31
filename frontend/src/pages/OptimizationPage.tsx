import { useState } from "react";
import { CheckCircle2, Cpu, Sliders } from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/contexts/AppContext";
import type { SimulationState } from "@/types/api";
import {
  ActionButton,
  ErrorBanner,
  Panel,
  PanelHeader,
  StatusBadge,
} from "@/components/ui/Primitives";

export function OptimizationPage({
  simState,
  onStateChange,
}: {
  simState: SimulationState | null;
  onStateChange: (s: SimulationState) => void;
}) {
  const { t } = useApp();
  const buildingCode = simState?.building_code || "nexus_hq";
  const [selectedCtrl, setSelectedCtrl] = useState<"rule_based" | "mpc" | "rl_ppo">("mpc");
  const [manualSetpoint, setManualSetpoint] = useState<number>(22.0);
  const [recommendations, setRecommendations] = useState<Array<Record<string, any>>>([]);
  const [note, setNote] = useState<string>("");
  const [rlStatus, setRlStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const fetchRecommendations = async (ctrl = selectedCtrl) => {
    setBusy(true);
    setErr(null);
    try {
      const res = await api.recommendOptimization({
        building_code: buildingCode,
        controller_type: ctrl,
      });
      setRecommendations(res.recommendations || []);
      setNote(res.note || "");
    } catch (e: any) {
      setErr(e?.message || "Failed to compute optimization recommendations");
    } finally {
      setBusy(false);
    }
  };

  const applyControllerToSim = async (ctrl: string) => {
    try {
      const next = await api.configureSim({ controller_type: ctrl });
      onStateChange(next);
    } catch (e: any) {
      setErr(e?.message || "Failed to switch active controller");
    }
  };

  const handleTrainPPO = async () => {
    setBusy(true);
    setErr(null);
    try {
      const res = await api.trainRL(4096);
      setRlStatus(`Trained ${res.algorithm} (${res.timesteps} steps) -> ${res.artifact}`);
    } catch (e: any) {
      setErr(e?.message || "RL training failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-slate-900 dark:text-white">{t.optimization.title}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">{t.optimization.subtitle}</p>
        </div>
        <StatusBadge tone="green">{t.optimization.badge}</StatusBadge>
      </div>

      {err && <ErrorBanner message={err} />}
      {rlStatus && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-700 dark:text-emerald-200">
          <CheckCircle2 className="h-4 w-4 text-emerald-500 dark:text-emerald-400" />
          <span>{rlStatus}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Panel
          className="lg:col-span-2"
          detail={{
            title: t.optimization.evalTitle,
            subtitle: t.optimization.evalSub,
            badge: "CONTROLLERS",
            metrics: [
              { label: "Selected", value: selectedCtrl.toUpperCase(), tone: "blue" },
              { label: "Live savings", value: simState?.energy_savings_pct != null ? `${simState.energy_savings_pct}%` : "-", tone: "green" },
            ],
            details: [
              { label: "RBC", value: "Rule-Based Control — fixed schedule/setpoint baseline" },
              { label: "MPC", value: "Model Predictive Control — forecast-based optimization under comfort constraints" },
              { label: "PPO", value: "Proximal Policy Optimization — learned closed-loop HVAC policy" },
            ],
            notes: note ? [note] : undefined,
          }}
        >
          <PanelHeader title={t.optimization.evalTitle} subtitle={t.optimization.evalSub} />
          <div className="flex flex-wrap items-center gap-2">
            {[
              { id: "rule_based", label: t.controllers.rule_based },
              { id: "mpc", label: t.controllers.mpc },
              { id: "rl_ppo", label: t.controllers.rl_ppo },
            ].map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => setSelectedCtrl(c.id as any)}
                className={`rounded-md border px-3 py-1.5 text-sm font-medium ${
                  selectedCtrl === c.id
                    ? "border-blue-500 bg-blue-600/15 text-blue-700 dark:bg-blue-600/20 dark:text-blue-300"
                    : "border-borderControl bg-panelElevated text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
                }`}
              >
                {c.label}
              </button>
            ))}
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-2.5">
            <ActionButton variant="primary" onClick={() => fetchRecommendations()} disabled={busy}>
              <Sliders className="h-3.5 w-3.5" />
              {busy ? t.optimization.evaluatingBtn : t.optimization.computeBtn}
            </ActionButton>
            <ActionButton variant="success" onClick={() => applyControllerToSim(selectedCtrl)}>
              <Cpu className="h-3.5 w-3.5" />
              {t.optimization.activateBtn.replace("{ctrl}", selectedCtrl.toUpperCase())}
            </ActionButton>
            <ActionButton variant="secondary" onClick={handleTrainPPO} disabled={busy}>
              {t.optimization.trainRlBtn}
            </ActionButton>
          </div>
          {note && <p className="mt-3 text-sm text-amber-600 dark:text-amber-300/90">{note}</p>}
        </Panel>

        <Panel
          detail={{
            title: t.optimization.liveVerifyTitle,
            subtitle: t.optimization.liveVerifySub,
            badge: "LIVE VERIFY",
            metrics: [
              { label: "Active controller", value: (simState?.controller_type ?? "-").toUpperCase(), tone: "blue" },
              { label: "Active energy", value: `${simState?.total_energy_kwh?.toFixed(3) ?? "-"} kWh`, tone: "amber" },
              { label: "RBC baseline", value: `${simState?.baseline_energy_kwh?.toFixed(3) ?? "-"} kWh`, tone: "slate" },
              { label: "Verified savings", value: simState?.energy_savings_pct != null ? `${simState.energy_savings_pct}%` : "-", tone: "green" },
            ],
            details: [{ label: "Manual setpoint", value: `${manualSetpoint.toFixed(1)} °C (range 17–28 °C)` }],
          }}
        >
          <PanelHeader title={t.optimization.liveVerifyTitle} subtitle={t.optimization.liveVerifySub} />
          <div className="space-y-2.5 text-sm">
            <div className="flex justify-between rounded border border-borderSubtle bg-subpanel px-3 py-2">
              <span className="text-slate-500 dark:text-slate-400">{t.optimization.activeCtrl}</span>
              <span className="font-semibold uppercase text-blue-600 dark:text-blue-300">
                {simState?.controller_type || "—"}
              </span>
            </div>
            <div className="flex justify-between rounded border border-borderSubtle bg-subpanel px-3 py-2">
              <span className="text-slate-500 dark:text-slate-400">{t.optimization.activeEnergy}</span>
              <span className="font-mono text-slate-900 dark:text-white">
                {simState?.total_energy_kwh?.toFixed(3) ?? "—"} kWh
              </span>
            </div>
            <div className="flex justify-between rounded border border-borderSubtle bg-subpanel px-3 py-2">
              <span className="text-slate-500 dark:text-slate-400">{t.optimization.rbcBaseline}</span>
              <span className="font-mono text-slate-700 dark:text-slate-300">
                {simState?.baseline_energy_kwh?.toFixed(3) ?? "—"} kWh
              </span>
            </div>
            <div className="flex justify-between rounded border border-borderSubtle bg-subpanel px-3 py-2">
              <span className="text-slate-500 dark:text-slate-400">{t.optimization.verifiedSavings}</span>
              <span className="font-mono font-semibold text-emerald-600 dark:text-emerald-400">
                {simState?.energy_savings_pct !== null && simState?.energy_savings_pct !== undefined
                  ? `${simState.energy_savings_pct}%`
                  : "—"}
              </span>
            </div>

            <div className="pt-1">
              <label className="block text-sm text-slate-500 dark:text-slate-400">
                {t.optimization.manualSetpoint}: {manualSetpoint.toFixed(1)} °C
              </label>
              <div className="mt-1 flex items-center gap-2">
                <input
                  type="range"
                  min={17}
                  max={28}
                  step={0.5}
                  value={manualSetpoint}
                  onChange={(e) => setManualSetpoint(Number(e.target.value))}
                  className="w-full accent-blue-500"
                />
                <ActionButton
                  variant="secondary"
                  onClick={() =>
                    api.configureSim({ controller_type: "manual", manual_setpoint_c: manualSetpoint }).then(onStateChange)
                  }
                >
                  {t.optimization.apply}
                </ActionButton>
              </div>
            </div>
          </div>
        </Panel>
      </div>

      <Panel
        detail={{
          title: t.optimization.tableTitle,
          subtitle: t.optimization.tableSub,
          badge: "RECOMMENDATIONS",
          metrics: [{ label: "Zones analyzed", value: String(recommendations.length), tone: "blue" }],
          details: recommendations.map((r) => ({
            label: `${r.zone_code} · ${r.recommended_setpoint_c}°C (${r.hvac_mode})`,
            value: `Est. ${r.expected_energy_kwh} kWh · savings ${r.expected_savings_pct ?? "-"}% · ${r.explanation?.why_chosen || r.expected_comfort_impact || "-"}`,
          })),
        }}
      >
        <PanelHeader title={t.optimization.tableTitle} subtitle={t.optimization.tableSub} />
        {recommendations.length === 0 ? (
          <p className="text-sm text-slate-500 dark:text-slate-400">{t.optimization.emptyPrompt}</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-start text-sm">
              <thead>
                <tr className="border-b border-borderSubtle text-slate-500 dark:text-slate-400">
                  <th className="py-2 pe-3">{t.optimization.colZone}</th>
                  <th className="py-2 pe-3">{t.optimization.colSetpoint}</th>
                  <th className="py-2 pe-3">{t.optimization.colMode}</th>
                  <th className="py-2 pe-3">{t.optimization.colEstEnergy}</th>
                  <th className="py-2 pe-3">{t.optimization.colModelDelta}</th>
                  <th className="py-2 pe-3">{t.optimization.colComfort}</th>
                  <th className="py-2">{t.optimization.colRationale}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-borderSubtle">
                {recommendations.map((r) => (
                  <tr key={r.zone_code} className="hover:bg-subpanel">
                    <td className="py-2 pe-3 font-mono text-blue-600 dark:text-blue-300">{r.zone_code}</td>
                    <td className="py-2 pe-3 font-mono font-semibold text-slate-900 dark:text-white">{r.recommended_setpoint_c}°C</td>
                    <td className="py-2 pe-3 uppercase text-slate-700 dark:text-slate-300">{r.hvac_mode}</td>
                    <td className="py-2 pe-3 font-mono text-slate-700 dark:text-slate-300">{r.expected_energy_kwh} kWh</td>
                    <td className="py-2 pe-3 font-mono text-emerald-600 dark:text-emerald-400">
                      {r.expected_savings_pct !== null ? `${r.expected_savings_pct}%` : "—"}
                    </td>
                    <td className="py-2 pe-3 text-slate-700 dark:text-slate-300">{r.expected_comfort_impact}</td>
                    <td className="py-2 text-slate-600 dark:text-slate-400">{r.explanation?.why_chosen}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}
