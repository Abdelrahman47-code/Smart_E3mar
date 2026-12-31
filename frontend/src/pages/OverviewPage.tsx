import { useEffect, useState } from "react";
import {
  Activity,
  Cpu,
  Flame,
  Gauge,
  Thermometer,
  TrendingDown,
  Users,
  Zap,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import { useApp } from "@/contexts/AppContext";
import type { DashboardSummary, SimulationState } from "@/types/api";
import {
  ErrorBanner,
  InsightCard,
  KpiCard,
  Panel,
  PanelHeader,
  type HoverDetailData,
} from "@/components/ui/Primitives";

function seriesDetail(
  title: string,
  subtitle: string,
  rows: any[] | undefined,
  key: string,
  unit = "",
  badge = "CHART PREVIEW"
): HoverDetailData {
  const nums = (rows || []).map((r) => Number(r?.[key])).filter((n) => Number.isFinite(n));
  const fmt = (n: number) => `${n.toFixed(2)}${unit}`;
  const bars = (rows || []).slice(0, 8).map((r) => {
    const label = String(r?.time ?? r?.floor ?? r?.zone_code ?? r?.hour ?? "—");
    const val = Number(r?.[key]) || 0;
    return { label, value: val, display: fmt(val) };
  });
  return {
    title,
    subtitle,
    badge,
    metrics: nums.length
      ? [
          { label: "Average", value: fmt(nums.reduce((a, b) => a + b, 0) / nums.length), tone: "blue" },
          { label: "Minimum", value: fmt(Math.min(...nums)), tone: "green" },
          { label: "Maximum", value: fmt(Math.max(...nums)), tone: "amber" },
          { label: "Samples", value: String(nums.length), tone: "slate" },
        ]
      : [{ label: "Samples", value: "0", tone: "slate" }],
    bars,
    footer: "Interactive chart summary · hover cards for full data",
  };
}

export function OverviewPage({ simState }: { simState: SimulationState | null }) {
  const { t } = useApp();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [windowSteps, setWindowSteps] = useState<number>(48);
  const [err, setErr] = useState<string | null>(null);
  const [whatIf, setWhatIf] = useState<any>(null);
  const [whatIfBusy, setWhatIfBusy] = useState(false);
  const [wf, setWf] = useState({ scenario: 'hot_weather', occupancy_multiplier: 1.0, tariff_per_kwh: 0.18, carbon_factor_kg_per_kwh: 0.42, comfort_min_c: 20.5, comfort_max_c: 24.5, steps: 48, controller_type: 'mpc' });

  useEffect(() => {
    let active = true;
    const bCode = simState?.building_code || "nexus_hq";
    api
      .getDashboardSummary(bCode, windowSteps)
      .then((res) => {
        if (active) {
          setSummary(res);
          setErr(null);
        }
      })
      .catch((e) => {
        if (active) setErr(e?.message || "Failed to load dashboard summary");
      });
    return () => {
      active = false;
    };
  }, [simState?.building_code, simState?.step_index, simState?.controller_type, windowSteps]);

  if (err) return <ErrorBanner message={err} />;

  const currKwh = simState?.total_energy_kwh ?? summary?.current_energy_kwh ?? 0;
  const predKwh = simState?.predicted_next_energy_kwh ?? summary?.predicted_energy_kwh;
  const savings = simState?.energy_savings_pct ?? summary?.energy_savings_pct;
  const avgTemp = simState?.avg_indoor_temp_c ?? summary?.avg_indoor_temp_c ?? 0;
  const occ = simState?.total_occupancy ?? summary?.total_occupancy ?? 0;
  const maxOcc = summary?.max_occupancy ?? 300;
  const hvacStatus = simState?.hvac_operational_status ?? summary?.hvac_status ?? "-";
  const optMode = simState?.controller_type ?? summary?.optimization_mode ?? "-";
  const tariff = simState?.electricity_price_per_kwh ?? 0.18;
  const carbonFactor = simState?.grid_carbon_kg_per_kwh ?? 0.42;
  const stepCost = simState?.total_cost_usd ?? currKwh * tariff;
  const stepCarbon = simState?.total_carbon_kg ?? currKwh * carbonFactor;

  const tooltipStyle = {
    backgroundColor: "var(--tooltip-bg)",
    borderColor: "var(--tooltip-border)",
    color: "var(--tooltip-text)",
    fontSize: 12,
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-slate-900 dark:text-white">
            {t.overview.title} - {summary?.building_name || "..."}
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            {t.overview.subtitle} ·{" "}
            <span className="text-blue-600 dark:text-blue-300">{summary?.data_source_label || "Simulator"}</span>
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-sm text-slate-500 dark:text-slate-400">{t.overview.historyWindow}</span>
          {[
            { steps: 16, label: t.overview.hours4 },
            { steps: 48, label: t.overview.hours12 },
            { steps: 96, label: t.overview.hours24 },
          ].map((opt) => (
            <button
              key={opt.steps}
              type="button"
              onClick={() => setWindowSteps(opt.steps)}
              className={`rounded-md border px-2.5 py-1 text-sm font-medium ${
                windowSteps === opt.steps
                  ? "border-blue-500 bg-blue-600/15 text-blue-700 dark:bg-blue-600/20 dark:text-blue-300"
                  : "border-borderControl bg-panelElevated text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {/* KPIs + carbon/cost */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <KpiCard
          label={t.overview.kpiEnergy}
          value={`${currKwh.toFixed(2)} kWh`}
          subvalue={t.overview.kpiEnergySub}
          icon={<Zap className="h-4 w-4" />}
          tone="blue"
          detail={{
            subtitle: t.overview.kpiEnergySub,
            metrics: [
              { label: "Step energy", value: `${currKwh.toFixed(4)} kWh`, tone: "blue" },
              { label: "Step cost", value: `$${stepCost.toFixed(4)}`, tone: "amber" },
              { label: "Step carbon", value: `${stepCarbon.toFixed(4)} kgCO2`, tone: "green" },
              { label: "Tariff", value: `$${tariff.toFixed(3)}/kWh`, tone: "slate" },
            ],
            details: [
              { label: "Building", value: `${simState?.building_code ?? summary?.building_name ?? "-"}` },
              { label: "Baseline (RBC)", value: `${(simState?.baseline_energy_kwh ?? 0).toFixed(3)} kWh` },
              { label: "Data source", value: summary?.data_source_label || "Simulator" },
            ],
          }}
        />
        <KpiCard
          label="Cost (this step)"
          value={`$${stepCost.toFixed(3)}`}
          subvalue={`Tariff $${tariff.toFixed(3)}/kWh`}
          icon={<TrendingDown className="h-4 w-4" />}
          tone="amber"
          detail={{
            subtitle: "Energy cost for the current simulation step",
            metrics: [
              { label: "Cost", value: `$${stepCost.toFixed(4)}`, tone: "amber" },
              { label: "Energy", value: `${currKwh.toFixed(4)} kWh`, tone: "blue" },
              { label: "Tariff", value: `$${tariff.toFixed(3)}/kWh`, tone: "slate" },
            ],
            details: [{ label: "Formula", value: `Step energy (${currKwh.toFixed(4)} kWh) × tariff ($${tariff.toFixed(3)}/kWh)` }],
          }}
        />
        <KpiCard
          label="Carbon (this step)"
          value={`${stepCarbon.toFixed(3)} kgCO2`}
          subvalue={`Grid ${carbonFactor.toFixed(2)} kg/kWh`}
          icon={<Flame className="h-4 w-4" />}
          tone="green"
          detail={{
            subtitle: "Grid carbon intensity for the current simulation step",
            metrics: [
              { label: "Carbon", value: `${stepCarbon.toFixed(4)} kgCO2`, tone: "green" },
              { label: "Grid factor", value: `${carbonFactor.toFixed(2)} kg/kWh`, tone: "slate" },
              { label: "Energy", value: `${currKwh.toFixed(4)} kWh`, tone: "blue" },
            ],
            details: [{ label: "Formula", value: `Step energy (${currKwh.toFixed(4)} kWh) × grid factor (${carbonFactor.toFixed(2)} kg/kWh)` }],
          }}
        />
        <KpiCard
          label={t.overview.kpiPredicted}
          value={predKwh !== null && predKwh !== undefined ? `${predKwh.toFixed(2)} kWh` : t.overview.kpiTrainPrompt}
          subvalue={predKwh !== null && predKwh !== undefined ? t.overview.kpiPredictedSub : t.overview.kpiTrainSub}
          icon={<Activity className="h-4 w-4" />}
          tone="blue"
          detail={{
            subtitle: predKwh !== null && predKwh !== undefined ? t.overview.kpiPredictedSub : t.overview.kpiTrainSub,
            metrics: [
              { label: "Predicted next step", value: predKwh !== null && predKwh !== undefined ? `${predKwh.toFixed(3)} kWh` : "Not trained", tone: "blue" },
              { label: "Current step", value: `${currKwh.toFixed(3)} kWh`, tone: "slate" },
            ],
            details: [{ label: "Model", value: "Multi-horizon regressor (XGBoost / Ridge / PatchTST), trained from the Prediction page." }],
          }}
        />
        <KpiCard
          label={t.overview.kpiSavings}
          value={savings !== null && savings !== undefined ? `${savings > 0 ? '+' : ''}${savings.toFixed(1)}%` : '-'}
          subvalue={`${t.overview.kpiBaseline}: ${(simState?.baseline_energy_kwh ?? 0).toFixed(2)} kWh`}
          icon={<TrendingDown className="h-4 w-4" />}
          tone={savings !== null && savings !== undefined && savings >= 0 ? 'green' : 'amber'}
          detail={{
            subtitle: "Energy savings vs rule-based baseline",
            metrics: [
              { label: "Savings", value: savings !== null && savings !== undefined ? `${savings.toFixed(2)}%` : "-", tone: "green" },
              { label: "Baseline", value: `${(simState?.baseline_energy_kwh ?? 0).toFixed(3)} kWh`, tone: "slate" },
              { label: "Actual", value: `${currKwh.toFixed(3)} kWh`, tone: "blue" },
            ],
            details: [{ label: "Controller", value: (simState?.controller_type ?? "-").toUpperCase() }],
          }}
        />
        <KpiCard
          label={t.overview.kpiTemp}
          value={`${avgTemp.toFixed(1)} C`}
          subvalue={t.overview.kpiTempBand}
          icon={<Thermometer className="h-4 w-4" />}
          tone={avgTemp >= 20.5 && avgTemp <= 24.5 ? 'green' : 'amber'}
          detail={{
            subtitle: t.overview.kpiTempBand,
            metrics: [
              { label: "Avg indoor", value: `${avgTemp.toFixed(2)} °C`, tone: "blue" },
              { label: "Comfort band", value: "20.5 – 24.5 °C", tone: "green" },
              { label: "Violations", value: String(simState?.comfort_violations_count ?? 0), tone: "amber" },
            ],
            details: [{ label: "Status", value: avgTemp >= 20.5 && avgTemp <= 24.5 ? "Within comfort band" : "Outside comfort band" }],
          }}
        />
        <KpiCard
          label={t.overview.kpiOcc}
          value={`${occ} / ${maxOcc}`}
          subvalue={`${Math.round((occ / Math.max(1, maxOcc)) * 100)}% ${t.overview.kpiCapacity}`}
          icon={<Users className="h-4 w-4" />}
          tone="slate"
          detail={{
            subtitle: "Building occupancy and capacity",
            metrics: [
              { label: "Occupancy", value: `${occ}`, tone: "blue" },
              { label: "Capacity", value: `${maxOcc}`, tone: "slate" },
              { label: "Utilization", value: `${Math.round((occ / Math.max(1, maxOcc)) * 100)}%`, tone: "green" },
            ],
          }}
        />
        <KpiCard
          label={t.overview.kpiHvac}
          value={hvacStatus.split('/')[0]?.trim() || 'Active'}
          subvalue={hvacStatus}
          icon={<Gauge className="h-4 w-4" />}
          tone="amber"
          detail={{
            subtitle: "HVAC operational status",
            details: [
              { label: "Full status", value: hvacStatus },
              { label: "Active controller", value: (simState?.controller_type ?? "-").toUpperCase() },
              { label: "Active zones", value: String(simState?.zones?.length ?? 0) },
            ],
          }}
        />
        <KpiCard
          label={t.overview.kpiOptMode}
          value={optMode.toUpperCase()}
          subvalue={t.overview.kpiOptSub}
          icon={<Cpu className="h-4 w-4" />}
          tone="green"
          detail={{
            subtitle: t.overview.kpiOptSub,
            metrics: [
              { label: "Controller", value: optMode.toUpperCase(), tone: "green" },
              { label: "Savings", value: savings !== null && savings !== undefined ? `${savings.toFixed(2)}%` : "-", tone: "blue" },
            ],
            details: [{ label: "Options", value: "Rule-Based Control (RBC), Model Predictive Control (MPC), PPO Reinforcement Learning" }],
          }}
        />
        <KpiCard
          label="Comfort violations"
          value={`${simState?.comfort_violations_count ?? 0}`}
          subvalue="Occupied zones outside band"
          icon={<Activity className="h-4 w-4" />}
          tone={(simState?.comfort_violations_count ?? 0) > 0 ? 'amber' : 'green'}
          detail={{
            subtitle: "Occupied zones outside the comfort band",
            metrics: [
              { label: "Violations", value: `${simState?.comfort_violations_count ?? 0}`, tone: "amber" },
              { label: "Avg indoor", value: `${avgTemp.toFixed(2)} °C`, tone: "blue" },
            ],
            details: [{ label: "Comfort band", value: "20.5 – 24.5 °C for occupied zones" }],
          }}
        />
      </div>

      {/* Predictive vs Prescriptive vs Explainable AI distinction bar */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        <InsightCard
          tone="blue"
          title={t.overview.predictiveTitle}
          metric={t.overview.predictiveBadge}
          desc={t.overview.predictiveDesc}
          detail={{
            title: t.overview.predictiveTitle,
            badge: t.overview.predictiveBadge,
            notes: [t.overview.predictiveDesc],
            details: [
              { label: "Models", value: "XGBoost, Ridge, PatchTST" },
              { label: "Targets", value: "Electricity (kWh), indoor temperature (°C)" },
              { label: "Horizons", value: "1h / 6h / 24h ahead" },
            ],
          }}
        />
        <InsightCard
          tone="green"
          title={t.overview.prescriptiveTitle}
          metric={t.overview.prescriptiveBadge}
          desc={t.overview.prescriptiveDesc}
          detail={{
            title: t.overview.prescriptiveTitle,
            badge: t.overview.prescriptiveBadge,
            notes: [t.overview.prescriptiveDesc],
            details: [
              { label: "Controllers", value: "RBC (baseline), MPC, PPO" },
              { label: "Constraints", value: "Comfort band 20.5–24.5 °C, tariff and carbon awareness" },
              { label: "Live savings", value: savings !== null && savings !== undefined ? `${savings.toFixed(2)}% vs baseline` : "Not available" },
            ],
          }}
        />
        <InsightCard
          tone="amber"
          title={t.overview.xaiTitle}
          metric={t.overview.xaiBadge}
          desc={t.overview.xaiDesc}
          detail={{
            title: t.overview.xaiTitle,
            badge: t.overview.xaiBadge,
            notes: [t.overview.xaiDesc],
            details: [
              { label: "Methods", value: "SHAP, PatchTST Input×Gradient, Conformal 95% intervals" },
              { label: "Decision log", value: "Per-zone controller rationale, benefits, and trade-offs" },
            ],
          }}
        />
      </div>

      {/* Carbon / cost summary */}
      <Panel
        detail={{
          title: "Cost & carbon (live)",
          subtitle: "Calculated from current step energy using configured tariff and grid factor",
          badge: "LIVE METRICS",
          metrics: [
            { label: "Step energy", value: `${currKwh.toFixed(4)} kWh`, tone: "blue" },
            { label: "Step cost", value: `$${stepCost.toFixed(4)}`, tone: "amber" },
            { label: "Step carbon", value: `${stepCarbon.toFixed(4)} kgCO2`, tone: "green" },
            { label: "Tariff", value: `$${tariff.toFixed(3)}/kWh`, tone: "slate" },
          ],
          details: [{ label: "Grid carbon factor", value: `${carbonFactor.toFixed(3)} kgCO2/kWh` }],
        }}
      >
        <PanelHeader title="Cost & carbon (live)" subtitle="Calculated from current step energy using configured tariff and grid factor" />
        <div className="grid grid-cols-2 gap-3 text-sm md:grid-cols-4">
          <div><div className="text-sm text-slate-500">Step energy</div><div className="font-semibold text-slate-800 dark:text-slate-100">{currKwh.toFixed(3)} kWh</div></div>
          <div><div className="text-sm text-slate-500">Step cost</div><div className="font-semibold text-slate-800 dark:text-slate-100">${stepCost.toFixed(4)}</div></div>
          <div><div className="text-sm text-slate-500">Step carbon</div><div className="font-semibold text-slate-800 dark:text-slate-100">{stepCarbon.toFixed(4)} kgCO2</div></div>
          <div><div className="text-sm text-slate-500">Factors</div><div className="font-semibold text-slate-800 dark:text-slate-100">${tariff.toFixed(3)}/kWh · {carbonFactor.toFixed(2)} kg/kWh</div></div>
        </div>
      </Panel>

      {/* Alerts / anomaly detection */}
      {((simState?.anomaly_alerts?.length ?? 0) > 0 || (simState?.waste_alerts?.length ?? 0) > 0) && (
        <Panel
          className="border-amber-500/40 bg-amber-500/5 py-3"
          detail={{
            title: "Real-time alerts & anomaly detection",
            badge: "ALERTS",
            notes: [
              ...(simState?.anomaly_alerts || []).map((a: any) => `[${a.severity}] ${a.type}: ${a.message}`),
              ...(simState?.waste_alerts || []).filter((w: string) => !(simState?.anomaly_alerts || []).some((a: any) => a.message === w)),
            ],
          }}
        >
          <div className="flex items-center gap-2 text-sm font-semibold text-amber-700 dark:text-amber-300">
            <Gauge className="h-4 w-4" />
            Real-time alerts & anomaly detection ({(simState?.anomaly_alerts?.length ?? 0) || (simState?.waste_alerts?.length ?? 0)})
          </div>
          <div className="mt-2 space-y-1.5">
            {(simState?.anomaly_alerts || []).map((a, idx) => (
              <div key={idx} className={`rounded-md border px-3 py-2 text-sm ${a.severity === 'high' ? 'border-red-300 bg-red-50 text-red-800 dark:bg-red-950/30 dark:text-red-200 dark:border-red-900/60' : 'border-amber-300 bg-amber-50 text-amber-800 dark:bg-amber-950/30 dark:text-amber-200 dark:border-amber-900/60'}`}>
                <span className="font-semibold uppercase mr-2">[{a.severity}] {a.type}</span>{a.message}
              </div>
            ))}
            {(simState?.waste_alerts || []).filter(w => !(simState?.anomaly_alerts||[]).some(a=>a.message===w)).map((w, i) => (
              <div key={`w-${i}`} className="rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-200">{w}</div>
            ))}
          </div>
        </Panel>
      )}

      {/* What-if scenario builder */}
      <Panel
        detail={{
          title: "What-if scenario builder",
          subtitle: "Compare energy/cost/carbon/comfort outcomes under live simulator physics",
          badge: "SCENARIO",
          metrics: whatIf
            ? [
                { label: "Total energy", value: `${whatIf.total_energy_kwh} kWh`, tone: "blue" },
                { label: "Total cost", value: `$${whatIf.total_cost_usd ?? "-"}`, tone: "amber" },
                { label: "Total carbon", value: `${whatIf.total_carbon_kg} kgCO2`, tone: "green" },
                { label: "Comfort violations", value: `${whatIf.comfort_violation_zone_steps ?? "-"}`, tone: "red" },
              ]
            : undefined,
          details: [
            { label: "Scenario", value: String(wf.scenario) },
            { label: "Controller", value: String(wf.controller_type).toUpperCase() },
            { label: "Parameters", value: `Occupancy ×${wf.occupancy_multiplier} · tariff $${wf.tariff_per_kwh}/kWh · grid ${wf.carbon_factor_kg_per_kwh} kg/kWh · comfort ${wf.comfort_min_c}–${wf.comfort_max_c} °C · ${wf.steps} steps` },
            { label: "Degree-hours outside band", value: whatIf ? String(whatIf.degree_hours_outside_band ?? "-") : "Run a scenario to compute" },
          ],
        }}
      >
        <PanelHeader title="What-if scenario builder" subtitle="Compare energy/cost/carbon/comfort outcomes under different tariffs, occupancy, weather, and comfort bands (uses live simulator model)." />
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4 lg:grid-cols-8 text-sm">
          <label className="block">Scenario
            <select className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-2 py-1" value={wf.scenario} onChange={e=>setWf({...wf, scenario:e.target.value})}>
              {['normal_weather','hot_weather','cold_weather','high_occupancy','low_occupancy','unexpected_temp_change','high_energy_demand'].map(s=><option key={s} value={s}>{s}</option>)}
            </select>
          </label>
          <label className="block">Controller
            <select className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-2 py-1" value={wf.controller_type} onChange={e=>setWf({...wf, controller_type:e.target.value})}>
              {['mpc','rl_ppo','rule_based'].map(s=><option key={s} value={s}>{s}</option>)}
            </select>
          </label>
          <label className="block">Occupancy x<input type="number" step="0.1" className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-2 py-1" value={wf.occupancy_multiplier} onChange={e=>setWf({...wf, occupancy_multiplier:Number(e.target.value)})} /></label>
          <label className="block">Tariff $/kWh<input type="number" step="0.01" className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-2 py-1" value={wf.tariff_per_kwh} onChange={e=>setWf({...wf, tariff_per_kwh:Number(e.target.value)})} /></label>
          <label className="block">Carbon kg/kWh<input type="number" step="0.01" className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-2 py-1" value={wf.carbon_factor_kg_per_kwh} onChange={e=>setWf({...wf, carbon_factor_kg_per_kwh:Number(e.target.value)})} /></label>
          <label className="block">Comfort min C<input type="number" step="0.5" className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-2 py-1" value={wf.comfort_min_c} onChange={e=>setWf({...wf, comfort_min_c:Number(e.target.value)})} /></label>
          <label className="block">Comfort max C<input type="number" step="0.5" className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-2 py-1" value={wf.comfort_max_c} onChange={e=>setWf({...wf, comfort_max_c:Number(e.target.value)})} /></label>
          <label className="block">Steps<input type="number" step="12" className="mt-1 w-full rounded-md border border-borderControl bg-panelElevated px-2 py-1" value={wf.steps} onChange={e=>setWf({...wf, steps:Number(e.target.value)})} /></label>
        </div>
        <div className="mt-3 flex items-center gap-2">
          <button disabled={whatIfBusy} onClick={async ()=>{ setWhatIfBusy(true); setErr(null); try { const r = await api.runWhatIf({ building_code: simState?.building_code || 'nexus_hq', ...wf }); setWhatIf(r);} catch(e:any){ setErr(e?.message||'What-if failed'); } finally { setWhatIfBusy(false);} }}
            className="rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50">{whatIfBusy ? 'Running...' : 'Run what-if'}</button>
          {whatIf && <span className="text-sm text-slate-500">Result: {whatIf.total_energy_kwh} kWh · ${whatIf.total_cost_usd ?? "-"} · {whatIf.total_carbon_kg} kgCO2 · comfort violations {whatIf.comfort_violation_zone_steps}</span>}
        </div>
        {whatIf && (
          <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-5 text-sm">
            <div className="rounded-md bg-slate-50 dark:bg-slate-900/40 p-3"><div className="text-sm text-slate-500">Energy</div><div className="font-semibold">{whatIf.total_energy_kwh} kWh</div></div>
            <div className="rounded-md bg-slate-50 dark:bg-slate-900/40 p-3"><div className="text-sm text-slate-500">Cost</div><div className="font-semibold">${whatIf.total_cost_usd ?? "-"}</div></div>
            <div className="rounded-md bg-slate-50 dark:bg-slate-900/40 p-3"><div className="text-sm text-slate-500">Carbon</div><div className="font-semibold">{whatIf.total_carbon_kg} kgCO2</div></div>
            <div className="rounded-md bg-slate-50 dark:bg-slate-900/40 p-3"><div className="text-sm text-slate-500">Comfort violation zone-steps</div><div className="font-semibold">{whatIf.comfort_violation_zone_steps}</div></div>
            <div className="rounded-md bg-slate-50 dark:bg-slate-900/40 p-3"><div className="text-sm text-slate-500">Degree-hours outside band</div><div className="font-semibold">{whatIf.degree_hours_outside_band}</div></div>
          </div>
        )}
      </Panel>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Panel detail={seriesDetail(t.overview.chartEnergyTitle, t.overview.chartEnergySub, summary?.history, "actual_energy_kwh", " kWh", "ACTUAL ENERGY")}>
          <PanelHeader title={t.overview.chartEnergyTitle} subtitle={t.overview.chartEnergySub} />
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={summary?.history || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                <XAxis dataKey="time" stroke="var(--chart-axis)" fontSize={11} />
                <YAxis stroke="var(--chart-axis)" fontSize={11} unit=" kWh" />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Area
                  type="monotone"
                  dataKey="actual_energy_kwh"
                  name={t.overview.actualSim}
                  stroke="#3b82f6"
                  fill="#3b82f6"
                  fillOpacity={0.18}
                  strokeWidth={2}
                />
                <Line
                  type="monotone"
                  dataKey="predicted_energy_kwh"
                  name={t.overview.predictedMl}
                  stroke="#10b981"
                  strokeDasharray="4 4"
                  strokeWidth={2}
                  dot={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel detail={seriesDetail(t.overview.chartTempTitle, t.overview.chartTempSub, summary?.history, "indoor_temp_c", " °C", "INDOOR TEMP")}>
          <PanelHeader title={t.overview.chartTempTitle} subtitle={t.overview.chartTempSub} />
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={summary?.history || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                <XAxis dataKey="time" stroke="var(--chart-axis)" fontSize={11} />
                <YAxis stroke="var(--chart-axis)" fontSize={11} unit="C" />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line
                  type="monotone"
                  dataKey="indoor_temp_c"
                  name={t.overview.avgIndoor}
                  stroke="#10b981"
                  strokeWidth={2}
                  dot={false}
                />
                <Line
                  type="monotone"
                  dataKey="outdoor_temp_c"
                  name={t.overview.outdoor}
                  stroke="#f59e0b"
                  strokeWidth={1.75}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Panel>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Panel detail={seriesDetail(t.overview.chartFloorTitle, t.overview.chartFloorSub, summary?.by_floor, "energy_kwh", " kWh", "BY FLOOR")}>
          <PanelHeader title={t.overview.chartFloorTitle} subtitle={t.overview.chartFloorSub} />
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary?.by_floor || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                <XAxis dataKey="floor" stroke="var(--chart-axis)" fontSize={11} />
                <YAxis stroke="var(--chart-axis)" fontSize={11} />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="energy_kwh" name={t.overview.energyKwh} fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel detail={seriesDetail(t.overview.chartZoneTitle, t.overview.chartZoneSub, summary?.by_zone, "energy_kwh", " kWh", "BY ZONE")}>
          <PanelHeader title={t.overview.chartZoneTitle} subtitle={t.overview.chartZoneSub} />
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={(summary?.by_zone || []).slice(0, 7)} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                <XAxis type="number" stroke="var(--chart-axis)" fontSize={11} />
                <YAxis type="category" dataKey="zone_code" stroke="var(--chart-axis)" fontSize={10} width={85} />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="energy_kwh" name={t.overview.energyKwh} fill="#10b981" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel detail={seriesDetail(t.overview.chartDailyTitle, t.overview.chartDailySub, summary?.daily_pattern, "avg_energy_kwh", " kWh", "DAILY PATTERN")}>
          <PanelHeader title={t.overview.chartDailyTitle} subtitle={t.overview.chartDailySub} />
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={summary?.daily_pattern || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                <XAxis dataKey="hour" stroke="var(--chart-axis)" fontSize={11} />
                <YAxis stroke="var(--chart-axis)" fontSize={11} />
                <Tooltip contentStyle={tooltipStyle} />
                <Area
                  type="monotone"
                  dataKey="avg_energy_kwh"
                  name={t.overview.avgKwh}
                  stroke="#f59e0b"
                  fill="#f59e0b"
                  fillOpacity={0.18}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Panel>
      </div>
    </div>
  );
}
