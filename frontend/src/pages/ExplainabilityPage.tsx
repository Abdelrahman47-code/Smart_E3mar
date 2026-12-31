import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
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

export function ExplainabilityPage({ simState }: { simState: SimulationState | null }) {
  const { t } = useApp();
  const [models, setModels] = useState<TrainedModel[]>([]);
  const [selectedModelId, setSelectedModelId] = useState<number | undefined>(undefined);
  const [sampleIdx] = useState<number>(-1);
  const [shapData, setShapData] = useState<Record<string, any> | null>(null);
  const [decisions, setDecisions] = useState<Array<Record<string, any>>>([]);
  const [decisionNote, setDecisionNote] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const loadAll = async (mId = selectedModelId, sIdx = sampleIdx) => {
    setLoading(true);
    setErr(null);
    try {
      const [mList, decRes] = await Promise.all([
        api.listModels(simState?.building_code),
        api.getDecisionExplanations(8),
      ]);
      setModels(mList);
      setDecisions(decRes.decisions || []);
      setDecisionNote(decRes.decision_note || "");

      const tabular = mList.filter((m) => m.model_type !== "lstm");
      const targetId = mId || tabular[0]?.id;
      if (targetId) {
        setSelectedModelId(targetId);
        const sData = await api.getShapExplanation(targetId, sIdx);
        setShapData(sData);
      } else {
        setShapData(null);
      }
    } catch (e: any) {
      setErr(e?.message || "Failed to load explainability data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [simState?.building_code, simState?.step_index]);

  const topSummaryFeatures: string[] = Array.from(
    new Set((shapData?.summary_points || []).map((p: any) => p.feature))
  );

  const tooltipStyle = {
    backgroundColor: "var(--tooltip-bg)",
    borderColor: "var(--tooltip-border)",
    color: "var(--tooltip-text)",
    fontSize: 11,
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-slate-900 dark:text-white">{t.explainability.title}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">{t.explainability.subtitle}</p>
        </div>
        <StatusBadge tone="amber">{t.explainability.badge}</StatusBadge>
      </div>

      {err && <ErrorBanner message={err} />}

      <Panel
        detail={{
          title: t.explainability.shapTitle,
          subtitle: shapData?.attribution_note || t.explainability.shapEmptyDesc,
          badge: "SHAP",
          details: shapData
            ? [
                { label: "Base value", value: String(shapData.base_value ?? "-") },
                { label: "Predicted value", value: String(shapData.predicted_value ?? "-") },
                { label: "Sample index", value: String(shapData.sample_index ?? "-") },
                { label: "Attribution note", value: String(shapData.attribution_note || "-") },
              ]
            : undefined,
          bars: (shapData?.global_importance || []).slice(0, 6).map((g: any) => ({
            label: String(g.feature),
            value: Number(g.mean_abs_shap) || 0,
            display: Number(g.mean_abs_shap)?.toFixed(4) ?? "-",
          })),
        }}
      >
        <PanelHeader
          title={t.explainability.shapTitle}
          subtitle={shapData?.attribution_note || t.explainability.shapEmptyDesc}
          action={
            <div className="flex flex-wrap items-center gap-2">
              <select
                value={selectedModelId || ""}
                onChange={(e) => {
                  const id = Number(e.target.value);
                  setSelectedModelId(id);
                  loadAll(id, sampleIdx);
                }}
                className="rounded-md border border-borderControl bg-panelElevated px-2.5 py-1 text-sm text-slate-800 dark:text-slate-200"
              >
                {models
                  .filter((m) => m.model_type !== "lstm")
                  .map((m) => (
                    <option key={m.id} value={m.id}>
                      #{m.id} {m.model_type} ({m.target}, {m.horizon_minutes}m)
                    </option>
                  ))}
              </select>
              <ActionButton variant="secondary" onClick={() => loadAll()} disabled={loading}>
                <RefreshCw className="h-3.5 w-3.5" /> {t.explainability.refresh}
              </ActionButton>
            </div>
          }
        />

        {!shapData || !shapData.supported ? (
          <EmptyState
            title={t.explainability.shapEmptyTitle}
            description={shapData?.reason || t.explainability.shapEmptyDesc}
          />
        ) : (
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <div>
              <div className="mb-2 text-sm font-semibold text-slate-800 dark:text-slate-200">
                {t.explainability.globalImp}
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={(shapData.global_importance || []).slice(0, 8)} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                    <XAxis type="number" stroke="var(--chart-axis)" fontSize={10} />
                    <YAxis type="category" dataKey="feature" stroke="var(--chart-axis)" fontSize={10} width={115} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Bar dataKey="mean_abs_shap" name="Mean |SHAP|" fill="#3b82f6" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div>
              <div className="mb-2 text-sm font-semibold text-slate-800 dark:text-slate-200">
                {t.explainability.summaryDist}
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart margin={{ left: 10, right: 10, top: 8, bottom: 8 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                    <XAxis type="number" dataKey="shap_value" name="SHAP Impact" stroke="var(--chart-axis)" fontSize={10} />
                    <YAxis
                      type="category"
                      dataKey="feature"
                      allowDuplicatedCategory={false}
                      stroke="var(--chart-axis)"
                      fontSize={10}
                      width={105}
                    />
                    <ZAxis range={[25, 25]} />
                    <Tooltip cursor={{ strokeDasharray: "3 3" }} contentStyle={tooltipStyle} />
                    <Scatter
                      data={(shapData.summary_points || []).filter((p: any) =>
                        topSummaryFeatures.includes(p.feature)
                      )}
                      fill="#38bdf8"
                    >
                      {(shapData.summary_points || []).map((entry: any, i: number) => (
                        <Cell
                          key={`cell-${i}`}
                          fill={entry.normalized_feature_value > 0.5 ? "#ef4444" : "#3b82f6"}
                          fillOpacity={0.75}
                        />
                      ))}
                    </Scatter>
                  </ScatterChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div>
              <div className="mb-2 flex items-center justify-between text-sm">
                <span className="font-semibold text-slate-800 dark:text-slate-200">
                  {t.explainability.localSample} #{shapData.sample_index}
                </span>
                <span className="font-mono text-slate-500 dark:text-slate-400">
                  {t.explainability.base} {shapData.base_value} → {t.explainability.pred} {shapData.predicted_value}
                </span>
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={(shapData.local_explanation || []).slice(0, 8)} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                    <XAxis type="number" stroke="var(--chart-axis)" fontSize={10} />
                    <YAxis type="category" dataKey="feature" stroke="var(--chart-axis)" fontSize={10} width={115} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Bar dataKey="shap_value" name="SHAP Contribution">
                      {(shapData.local_explanation || []).slice(0, 8).map((entry: any, idx: number) => (
                        <Cell key={`loc-${idx}`} fill={entry.shap_value >= 0 ? "#ef4444" : "#10b981"} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}
      </Panel>

      <Panel>
        <PanelHeader title={t.explainability.controlTitle} subtitle={decisionNote} />
        {decisions.length === 0 ? (
          <EmptyState title={t.explainability.controlEmptyTitle} description={t.explainability.controlEmptyDesc} />
        ) : (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {decisions.slice(0, 6).map((d) => {
              const exp = d.explanation || {};
              return (
                  <div key={d.id} className="rounded-lg border border-borderSubtle bg-subpanel p-3.5 text-sm">
                    <div className="flex items-center justify-between border-b border-borderSubtle pb-2">
                      <div>
                        <span className="font-mono font-semibold text-blue-600 dark:text-blue-300">{d.zone_code}</span>
                        <span className="ms-2 text-slate-500 dark:text-slate-400">
                          {t.topbar.step} {d.step_index}
                        </span>
                      </div>
                      <StatusBadge tone="green">
                        {d.controller_type.toUpperCase()} · {d.recommended_setpoint_c}°C ({d.hvac_mode})
                      </StatusBadge>
                    </div>
                    <div className="mt-2.5 space-y-1.5 text-slate-700 dark:text-slate-300">
                      <div>
                        <span className="font-semibold text-slate-900 dark:text-slate-200">{t.explainability.conditions}: </span>
                        {exp.current_conditions?.zone_temp_c}°C / {exp.current_conditions?.outdoor_temp_c}°C · {exp.current_conditions?.occupancy ?? exp.current_conditions?.occupancy_ratio} · ${exp.current_conditions?.tariff_per_kwh}/kWh
                      </div>
                      <div>
                        <span className="font-semibold text-slate-900 dark:text-slate-200">{t.explainability.predictedDrift}: </span>
                        {exp.predicted_conditions?.predicted_next_temp_c ?? "—"}°C
                        {exp.predicted_conditions?.mpc_1h_projected_temp_c ? ` · 1h MPC ${exp.predicted_conditions.mpc_1h_projected_temp_c}°C` : ""}
                      </div>
                      <div>
                        <span className="font-semibold text-blue-600 dark:text-blue-300">{t.explainability.whyChosen}: </span>
                        {exp.why_chosen}
                      </div>
                      <div>
                        <span className="font-semibold text-emerald-600 dark:text-emerald-300">{t.explainability.benefits}: </span>
                        {exp.expected_benefits}
                      </div>
                      <div>
                        <span className="font-semibold text-amber-600 dark:text-amber-300">{t.explainability.tradeoffs}: </span>
                        {exp.trade_offs}
                      </div>
                    </div>
                  </div>
                );
              })}
          </div>
        )}
      </Panel>
    </div>
  );
}

