import { useEffect, useState } from "react";
import { LineChart as LineIcon, Play, Sparkles } from "lucide-react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import { useApp } from "@/contexts/AppContext";
import type { SimulationState, TrainedModel } from "@/types/api";

import {
  ActionButton,
  EmptyState,
  ErrorBanner,
  Panel,
  PanelHeader,
  StatusBadge,
} from "@/components/ui/Primitives";

const MODEL_TYPES = [
  { id: "linear_regression", label: "Linear Regression (Ridge)" },
  { id: "random_forest", label: "Random Forest (with 95% CI)" },
  { id: "xgboost", label: "XGBoost" },
  { id: "lstm", label: "PyTorch LSTM (Sequence)" },
];

export function PredictionPage({ simState }: { simState: SimulationState | null }) {
  const { theme, t } = useApp();
  const buildingCode = simState?.building_code || "nexus_hq";
  const [target, setTarget] = useState<"energy_kwh" | "indoor_temp_c">("energy_kwh");
  const [horizon, setHorizon] = useState<number>(60);
  const [selectedModels, setSelectedModels] = useState<string[]>([
    "linear_regression",
    "random_forest",
    "xgboost",
  ]);
  const [models, setModels] = useState<TrainedModel[]>([]);
  const [featureDocs, setFeatureDocs] = useState<Record<string, string>>({});
  const [forecastRes, setForecastRes] = useState<Record<string, any> | null>(null);
  const [training, setTraining] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const HORIZONS = [
    { min: 15, label: t.prediction.min15 },
    { min: 60, label: t.prediction.hour1 },
    { min: 360, label: t.prediction.hour6 },
    { min: 1440, label: t.prediction.hour24 },
  ];

  const loadModels = async () => {
    try {
      const [m, f] = await Promise.all([api.listModels(buildingCode), api.getFeatureDocs()]);
      setModels(m);
      setFeatureDocs(f);
    } catch (e: any) {
      setErr(e?.message || "Failed to load models");
    }
  };

  useEffect(() => {
    loadModels();
  }, [buildingCode]);

  const handleTrain = async () => {
    if (selectedModels.length === 0) return;
    setTraining(true);
    setErr(null);
    try {
      await api.trainModels({
        building_code: buildingCode,
        target,
        horizon_minutes: horizon,
        model_types: selectedModels,
        days: 21,
        seed: 42,
      });
      await loadModels();
      const fc = await api.runForecast({
        building_code: buildingCode,
        target,
        horizon_minutes: horizon,
      });
      setForecastRes(fc);
    } catch (e: any) {
      setErr(e?.message || "Training failed");
    } finally {
      setTraining(false);
    }
  };

  const handleForecast = async (modelId?: number) => {
    setErr(null);
    try {
      const fc = await api.runForecast({
        building_code: buildingCode,
        target,
        horizon_minutes: horizon,
        model_id: modelId,
      });
      setForecastRes(fc);
    } catch (e: any) {
      setErr(e?.message || "Forecast failed");
    }
  };

  const toggleModel = (id: string) => {
    setSelectedModels((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-slate-900 dark:text-white">{t.prediction.title}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">{t.prediction.subtitle}</p>
        </div>
        <StatusBadge tone="blue">{t.prediction.badge}</StatusBadge>
      </div>

      {err && <ErrorBanner message={err} />}

      <Panel>
        <PanelHeader title={t.prediction.trainCardTitle} subtitle={t.prediction.trainCardSub} />
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400">
              {t.prediction.targetLabel}
            </label>
            <select
              value={target}
              onChange={(e) => setTarget(e.target.value as any)}
              className="mt-1.5 w-full rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm text-slate-800 dark:text-slate-200"
            >
              <option value="energy_kwh">{t.prediction.targetEnergy}</option>
              <option value="indoor_temp_c">{t.prediction.targetTemp}</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400">
              {t.prediction.horizonLabel}
            </label>
            <select
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
              className="mt-1.5 w-full rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm text-slate-800 dark:text-slate-200"
            >
              {HORIZONS.map((h) => (
                <option key={h.min} value={h.min}>
                  {h.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400">
              {t.prediction.candidateLabel}
            </label>
            <div className="mt-1.5 flex flex-wrap gap-2">
              {MODEL_TYPES.map((m) => (
                <label
                  key={m.id}
                  className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-borderControl bg-panelElevated px-2 py-1 text-sm text-slate-700 dark:text-slate-300"
                >
                  <input
                    type="checkbox"
                    checked={selectedModels.includes(m.id)}
                    onChange={() => toggleModel(m.id)}
                    className="accent-blue-500"
                  />
                  {m.label}
                </label>
              ))}
            </div>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-3">
          <ActionButton variant="primary" onClick={handleTrain} disabled={training || selectedModels.length === 0}>
            <Play className="h-3.5 w-3.5" />
            {training ? t.prediction.trainingBtn : t.prediction.trainBtn}
          </ActionButton>
          <ActionButton variant="secondary" onClick={() => handleForecast()} disabled={models.length === 0}>
            <Sparkles className="h-3.5 w-3.5" />
            {t.prediction.forecastBtn}
          </ActionButton>
        </div>
      </Panel>

      {forecastRes && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Panel
            className="lg:col-span-1"
            detail={{
              title: t.prediction.latestForecast,
              subtitle: `${forecastRes.model_type} · ${forecastRes.horizon_minutes}m`,
              badge: "FORECAST",
              metrics: [
                { label: "Predicted", value: `${forecastRes.forecast?.predicted_value ?? "-"} ${forecastRes.target === "energy_kwh" ? "kWh" : "°C"}`, tone: "blue" },
                { label: "MAE", value: String(forecastRes.metrics?.mae ?? "-"), tone: "slate" },
                { label: "RMSE", value: String(forecastRes.metrics?.rmse ?? "-"), tone: "amber" },
                { label: "R²", value: String(forecastRes.metrics?.r2 ?? "-"), tone: "green" },
              ],
              details: [
                { label: "Target", value: String(forecastRes.target ?? "-") },
                { label: "MAPE", value: `${forecastRes.metrics?.mape ?? "-"}%` },
                { label: "95% CI", value: forecastRes.forecast?.uncertainty_supported ? `[${forecastRes.forecast.lower_ci}, ${forecastRes.forecast.upper_ci}]` : "Not calibrated" },
                { label: "Dataset source", value: String(forecastRes.dataset_source ?? "-") },
              ],
            }}
          >
            <PanelHeader
              title={t.prediction.latestForecast}
              subtitle={`${forecastRes.model_type} · ${forecastRes.horizon_minutes}m`}
            />
            <div className="space-y-3">
              <div className="rounded-lg border border-blue-500/30 bg-blue-500/10 p-4">
                <div className="text-sm text-blue-700 dark:text-blue-300">{forecastRes.target}</div>
                <div className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
                  {forecastRes.forecast?.predicted_value}{" "}
                  <span className="text-sm font-normal text-slate-600 dark:text-slate-300">
                    {forecastRes.target === "energy_kwh" ? "kWh" : "C"}
                  </span>
                </div>
                {forecastRes.forecast?.uncertainty_supported && (
                  <div className="mt-1.5 text-sm text-slate-700 dark:text-slate-300">
                    95% CI: [{forecastRes.forecast.lower_ci}, {forecastRes.forecast.upper_ci}]
                  </div>
                )}
              </div>

              <div className="grid grid-cols-2 gap-2 text-sm">
                <div className="rounded border border-borderSubtle bg-subpanel p-2.5">
                  <div className="text-slate-500 dark:text-slate-400">{t.prediction.testMae}</div>
                  <div className="font-mono font-semibold text-slate-900 dark:text-white">{forecastRes.metrics?.mae}</div>
                </div>
                <div className="rounded border border-borderSubtle bg-subpanel p-2.5">
                  <div className="text-slate-500 dark:text-slate-400">{t.prediction.testRmse}</div>
                  <div className="font-mono font-semibold text-slate-900 dark:text-white">{forecastRes.metrics?.rmse}</div>
                </div>
                <div className="rounded border border-borderSubtle bg-subpanel p-2.5">
                  <div className="text-slate-500 dark:text-slate-400">{t.prediction.testMape}</div>
                  <div className="font-mono font-semibold text-slate-900 dark:text-white">{forecastRes.metrics?.mape}%</div>
                </div>
                <div className="rounded border border-borderSubtle bg-subpanel p-2.5">
                  <div className="text-slate-500 dark:text-slate-400">{t.prediction.testR2}</div>
                  <div className="font-mono font-semibold text-emerald-600 dark:text-emerald-400">{forecastRes.metrics?.r2}</div>
                </div>
              </div>
              <p className="text-sm text-slate-500 dark:text-slate-400">
                {t.prediction.source}: {forecastRes.dataset_source}
              </p>
            </div>
          </Panel>

          <Panel
            className="lg:col-span-2"
            detail={{
              title: t.prediction.actualVsPredTitle,
              subtitle: t.prediction.actualVsPredSub,
              badge: "TEST SPLIT",
              metrics: [
                { label: "Test points", value: String((forecastRes.test_actual_vs_predicted || []).length), tone: "blue" },
                { label: "R²", value: String(forecastRes.metrics?.r2 ?? "-"), tone: "green" },
                { label: "RMSE", value: String(forecastRes.metrics?.rmse ?? "-"), tone: "amber" },
              ],
              bars: (forecastRes.test_actual_vs_predicted || []).slice(-6).map((p: any) => ({
                label: String(p.time ?? "-").slice(11, 16),
                value: Number(p.actual) || 0,
                display: `actual ${p.actual} · pred ${p.predicted}`,
              })),
            }}
          >
            <PanelHeader title={t.prediction.actualVsPredTitle} subtitle={t.prediction.actualVsPredSub} />
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={forecastRes.test_actual_vs_predicted || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                  <XAxis dataKey="time" tickFormatter={(v) => String(v).slice(11, 16)} stroke="var(--chart-axis)" fontSize={10} />
                  <YAxis stroke="var(--chart-axis)" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "var(--tooltip-bg)",
                      borderColor: "var(--tooltip-border)",
                      color: "var(--tooltip-text)",
                      fontSize: 11,
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Area
                    type="monotone"
                    dataKey="upper_ci"
                    name="Upper 95% CI"
                    stroke="none"
                    fill="#3b82f6"
                    fillOpacity={0.12}
                  />
                  <Line
                    type="monotone"
                    dataKey="actual"
                    name="Actual (Test)"
                    stroke={theme === "dark" ? "#f8fafc" : "#0f172a"}
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line type="monotone" dataKey="predicted" name="Predicted" stroke="#10b981" strokeWidth={2} dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </Panel>
        </div>
      )}

      <Panel
        detail={{
          title: t.prediction.registryTitle,
          subtitle: "Model registry: metadata (window/features/metrics/seed/artifact). Promote/rollback per building+target+horizon.",
          badge: "REGISTRY",
          metrics: [
            { label: "Total models", value: String(models.length), tone: "blue" },
            { label: "Promoted", value: String(models.filter((m) => (m as any).is_promoted).length), tone: "green" },
          ],
          details: models.slice(0, 6).map((m) => ({
            label: `#${m.id} ${m.model_type} · ${m.target} · ${m.horizon_minutes}m`,
            value: `RMSE ${m.metrics?.rmse ?? "-"} · R² ${m.metrics?.r2 ?? "-"}${((m as any).is_promoted) ? " · PROMOTED" : ""}`,
          })),
        }}
      >
        <PanelHeader title={t.prediction.registryTitle} subtitle="Model registry: metadata (window/features/metrics/seed/artifact). Promote/rollback per building+target+horizon." />
        {models.length === 0 ? (
          <EmptyState title={t.prediction.emptyTitle} description={t.prediction.emptyDesc} />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-start text-sm">
              <thead>
                <tr className="border-b border-borderSubtle text-slate-500 dark:text-slate-400">
                  <th className="py-2 pe-3">ID</th>
                  <th className="py-2 pe-3">{t.prediction.colModel}</th>
                  <th className="py-2 pe-3">{t.prediction.colTarget}</th>
                  <th className="py-2 pe-3">{t.prediction.colHorizon}</th>
                  <th className="py-2 pe-3">Seed</th>
                  <th className="py-2 pe-3">{t.prediction.colSamples}</th>
                  <th className="py-2 pe-3">RMSE</th>
                  <th className="py-2 pe-3">R2</th>
                  <th className="py-2 pe-3">Promoted</th>
                  <th className="py-2 pe-3">Artifact</th>
                  <th className="py-2 pe-3">{t.prediction.colAction}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-borderSubtle">
                {models.map((m) => (
                  <tr key={m.id} className="hover:bg-subpanel">
                    <td className="py-2 pe-3 font-mono text-slate-500">#{m.id}</td>
                    <td className="py-2 pe-3 font-medium text-slate-900 dark:text-white">{m.model_type}</td>
                    <td className="py-2 pe-3 text-slate-700 dark:text-slate-300">{m.target}</td>
                    <td className="py-2 pe-3 text-slate-700 dark:text-slate-300">{m.horizon_minutes}m</td>
                    <td className="py-2 pe-3 font-mono text-slate-500">{m.seed}</td>
                    <td className="py-2 pe-3 font-mono text-slate-500 dark:text-slate-400">{m.train_samples}/{m.val_samples}/{m.test_samples}</td>
                    <td className="py-2 pe-3 font-mono text-slate-800 dark:text-slate-200">{m.metrics.rmse}</td>
                    <td className="py-2 pe-3 font-mono text-emerald-600 dark:text-emerald-400">{m.metrics.r2}</td>
                    <td className="py-2 pe-3">{(m as any).is_promoted ? <span className="text-emerald-600 font-semibold">PROMOTED</span> : <span className="text-slate-400">-</span>}</td>
                    <td className="py-2 pe-3 text-sm text-slate-500 max-w-[200px] truncate" title={m.artifact_path}>{m.artifact_path}</td>
                    <td className="py-2">
                      <div className="flex flex-wrap gap-2">
                        <button type="button" onClick={() => handleForecast(m.id)} className="inline-flex items-center gap-1 rounded border border-blue-500/40 bg-blue-500/10 px-2 py-0.5 text-sm text-blue-700 hover:bg-blue-500/20 dark:text-blue-300"><LineIcon className="h-3 w-3" /> {t.prediction.inspect}</button>
                        <button type="button" onClick={async()=>{ await api.promoteModel(m.id); const ms=await api.listModels(buildingCode); setModels(ms); }} className="rounded border border-emerald-500/40 px-2 py-0.5 text-sm text-emerald-700 dark:text-emerald-300 hover:bg-emerald-500/10">Promote</button>
                        <button type="button" onClick={async()=>{ await api.rollbackModel(m.id); const ms=await api.listModels(buildingCode); setModels(ms); }} className="rounded border border-amber-500/40 px-2 py-0.5 text-sm text-amber-700 dark:text-amber-300 hover:bg-amber-500/10">Rollback</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      <Panel>
        <PanelHeader title={t.prediction.featureTitle} subtitle={t.prediction.featureSub} />
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(featureDocs).map(([name, desc]) => (
            <div key={name} className="rounded border border-borderSubtle bg-subpanel p-2.5 text-sm">
              <div className="font-mono text-blue-600 dark:text-blue-300">{name}</div>
              <div className="mt-0.5 text-slate-600 dark:text-slate-400">{desc}</div>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}
