import { useEffect, useState } from "react";
import { Download, FileText, FlaskConical, Play } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import { useApp } from "@/contexts/AppContext";
import {
  ActionButton,
  EmptyState,
  ErrorBanner,
  Panel,
  PanelHeader,
  StatusBadge,
} from "@/components/ui/Primitives";

export function ExperimentsPage() {
  const { t } = useApp();
  const [catalog, setCatalog] = useState<Record<string, { name: string; category: string }>>({});
  const [runs, setRuns] = useState<Array<Record<string, any>>>([]);
  const [selectedCode, setSelectedCode] = useState<string>("EXP-2");
  const [steps, setSteps] = useState<number>(48);
  const [horizonHours, setHorizonHours] = useState<number>(1);
  const [seed, setSeed] = useState<number>(42);
  const [multiSeed, setMultiSeed] = useState<boolean>(false);
  const [seedList, setSeedList] = useState<string>("42,43,44,45,46");
  const [activeRun, setActiveRun] = useState<Record<string, any> | null>(null);
  const [running, setRunning] = useState(false);
  const [reportPath, setReportPath] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const loadData = async () => {
    try {
      const [cat, history] = await Promise.all([api.getExperimentCatalog(), api.listExperiments()]);
      setCatalog(cat);
      setRuns(history);
      if (!activeRun && history.length > 0) {
        setActiveRun({ id: history[0].id, ...history[0].results, seed: history[0].seed });
      }
    } catch (e: any) {
      setErr(e?.message || "Failed to load experiments");
    }
  };

  useEffect(() => { loadData(); }, []);

  const handleRun = async () => {
    setRunning(true);
    setErr(null);
    setReportPath(null);
    try {
      const seeds = seedList.split(",").map(s => Number(s.trim())).filter(n => Number.isFinite(n));
      const res = await api.runExperiment({
        experiment_code: selectedCode,
        building_code: "nexus_hq",
        unseen_building_code: "meridian_annex",
        steps,
        horizon_hours: horizonHours,
        seed,
        seeds: multiSeed && seeds.length > 1 ? seeds : undefined,
      });
      setActiveRun(res);
      await loadData();
    } catch (e: any) {
      setErr(e?.message || "Experiment execution failed");
    } finally {
      setRunning(false);
    }
  };

  const rows: Array<Record<string, any>> = activeRun?.rows || [];
  const columns = rows.length > 0 ? Object.keys(rows[0]) : [];
  const sig = activeRun?.significance_tests || [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-slate-900 dark:text-white">{t.experiments.title}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">{t.experiments.subtitle}</p>
        </div>
        <StatusBadge tone="blue">{t.experiments.badge}</StatusBadge>
      </div>

      {err && <ErrorBanner message={err} />}

      <Panel>
        <PanelHeader title={t.experiments.configTitle} subtitle={t.experiments.configSub} />
        <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
          <div className="md:col-span-2">
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400">{t.experiments.selectExp}</label>
            <select value={selectedCode} onChange={(e) => setSelectedCode(e.target.value)}
              className="mt-1.5 w-full rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm text-slate-800 dark:text-slate-200">
              {Object.entries(catalog).map(([code, meta]) => (
                <option key={code} value={code}>{code}: {meta.name}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400">
              {["EXP-9", "EXP-10", "EXP-11", "EXP-12", "EXP-13", "EXP-14"].includes(selectedCode)
                ? "Forecast Horizon"
                : t.experiments.horizonLabel}
            </label>
            {["EXP-9", "EXP-10", "EXP-11", "EXP-12", "EXP-13", "EXP-14"].includes(selectedCode) ? (
              <select value={horizonHours} onChange={(e) => setHorizonHours(Number(e.target.value))}
                className="mt-1.5 w-full rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm text-slate-800 dark:text-slate-200">
                <option value={1}>1 hour ahead (h=1)</option>
                <option value={6}>6 hours ahead (h=6)</option>
                <option value={24}>24 hours ahead (h=24)</option>
              </select>
            ) : (
              <select value={steps} onChange={(e) => setSteps(Number(e.target.value))}
                className="mt-1.5 w-full rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm text-slate-800 dark:text-slate-200">
                <option value={24}>{t.experiments.steps24}</option>
                <option value={48}>{t.experiments.steps48}</option>
                <option value={96}>{t.experiments.steps96}</option>
              </select>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400">{t.experiments.seedLabel}</label>
            <input type="number" value={seed} onChange={(e) => setSeed(Number(e.target.value))}
              className="mt-1.5 w-full rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm text-slate-800 dark:text-slate-200" />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
            <input type="checkbox" checked={multiSeed} onChange={e => setMultiSeed(e.target.checked)} />
            Multi-seed mode (mean ± std / 95% CI + significance)
          </label>
          {multiSeed && (
            <input value={seedList} onChange={e => setSeedList(e.target.value)}
              className="w-72 rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm text-slate-800 dark:text-slate-200"
              placeholder="42,43,44,45,46" />
          )}
        </div>

        <div className="mt-5 flex flex-wrap items-center gap-2">
          <ActionButton onClick={handleRun} disabled={running}>
            {running ? <FlaskConical className="h-4 w-4 animate-pulse" /> : <Play className="h-4 w-4" />}
            {running ? t.experiments.runningBtn : `${t.experiments.runBtn} ${selectedCode}`}
          </ActionButton>

          {activeRun?.id && (
            <>
              <a href={api.getExperimentExportUrl(activeRun.id)}
                className="inline-flex items-center gap-2 rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800">
                <Download className="h-4 w-4" /> {t.experiments.exportCsv}
              </a>
              <a href={api.getExperimentArtifactUrl(activeRun.id, "json")}
                className="inline-flex items-center gap-2 rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800">
                <Download className="h-4 w-4" /> Download JSON artifact
              </a>
              <ActionButton variant="secondary" onClick={async () => {
                if (!activeRun?.id) return;
                const r = await api.generateExperimentReport(activeRun.id);
                setReportPath(r.report_name || r.report_path);
                window.open(api.getReportFileUrl(r.report_name), "_blank");
              }}>
                <FileText className="h-4 w-4" /> One-click HTML report
              </ActionButton>
            </>
          )}
        </div>
        {reportPath && <p className="mt-2 text-sm text-slate-500">Report generated: {reportPath}</p>}
      </Panel>

      {activeRun ? (
        <>
          <Panel
            detail={{
              title: `${activeRun.experiment_code}: ${activeRun.name}`,
              subtitle: activeRun.summary,
              badge: "EXPERIMENT RESULT",
              metrics: [
                { label: "Code", value: String(activeRun.experiment_code ?? "-"), tone: "blue" },
                { label: "Seeds", value: Array.isArray(activeRun.seeds) ? activeRun.seeds.join(", ") : String(activeRun.seed ?? "-"), tone: "slate" },
                { label: "Rows", value: String(rows.length), tone: "green" },
              ],
              details: [
                { label: "Summary", value: String(activeRun.summary ?? "-") },
                { label: "Artifact", value: String(activeRun.artifact_json_path ?? "-") },
                { label: "Chart metric", value: String(activeRun.chart_metric ?? "-") },
              ],
              bars: activeRun.chart_metric
                ? rows.slice(0, 6).map((r: any) => ({
                    label: String(r[activeRun.x_key || "label"] ?? "-"),
                    value: Number(r[activeRun.chart_metric]) || 0,
                    display: String(r[activeRun.chart_metric] ?? "-"),
                  }))
                : undefined,
            }}
          >
            <PanelHeader title={`${activeRun.experiment_code}: ${activeRun.name}`} subtitle={activeRun.summary} />
            <div className="mb-4 flex flex-wrap gap-2 text-sm text-slate-500">
              <span>Seed(s): {Array.isArray(activeRun.seeds) ? activeRun.seeds.join(", ") : activeRun.seed}</span>
              {activeRun.multi_seed && <StatusBadge tone="green">Multi-seed aggregated (n={activeRun.seeds?.length})</StatusBadge>}
              {activeRun.artifact_json_path && <span className="truncate" title={activeRun.artifact_json_path}>Artifact: {activeRun.artifact_json_path}</span>}
            </div>

            {rows.length > 0 && (
              <div className="overflow-auto">
                <table className="min-w-full text-left text-sm">
                  <thead className="bg-slate-100 text-slate-600 dark:bg-slate-900/70 dark:text-slate-400">
                    <tr>{columns.map((c) => (<th key={c} className="px-3 py-2 font-medium whitespace-nowrap">{c}</th>))}</tr>
                  </thead>
                  <tbody>
                    {rows.map((row, idx) => (
                      <tr key={idx} className="border-t border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-900/40">
                        {columns.map((c) => {
                          const v = row[c];
                          const display = typeof v === "number" ? (Math.abs(v) >= 100 ? v.toFixed(2) : v.toFixed(4)) : (typeof v === "object" ? JSON.stringify(v) : String(v ?? "-"));
                          return <td key={c} className="px-3 py-2 font-mono text-sm text-slate-700 dark:text-slate-300 whitespace-nowrap">{display}</td>;
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {activeRun.chart_metric && rows.length > 0 && (
              <div className="mt-5 h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={rows} margin={{ left: 8, right: 16, top: 10, bottom: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                    <XAxis dataKey={activeRun.x_key || "label"} tick={{ fill: "var(--chart-axis)", fontSize: 11 }} />
                    <YAxis tick={{ fill: "var(--chart-axis)", fontSize: 11 }} />
                    <Tooltip contentStyle={{ backgroundColor: "var(--tooltip-bg)", borderColor: "var(--tooltip-border)", color: "var(--tooltip-text)" }} />
                    <Bar dataKey={activeRun.chart_metric} fill="#3b82f6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </Panel>

          {activeRun.neural_attribution?.feature_importance && (
            <Panel
              detail={{
                title: "PatchTST Neural Attribution",
                subtitle: activeRun.neural_attribution.method || "Input×Gradient channel importance",
                badge: "ATTRIBUTION",
                bars: Object.entries(activeRun.neural_attribution.feature_importance || {})
                  .slice(0, 8)
                  .map(([feature, importance]: [string, any]) => ({
                    label: feature,
                    value: Number(importance) || 0,
                    display: Number(importance)?.toFixed(4) ?? "-",
                  })),
              }}
            >
              <PanelHeader
                title="PatchTST Neural Attribution"
                subtitle={activeRun.neural_attribution.method || "Input×Gradient channel importance"}
              />
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={Object.entries(activeRun.neural_attribution.feature_importance)
                      .slice(0, 10)
                      .map(([feature, importance]) => ({ feature, importance }))}
                    layout="vertical"
                    margin={{ left: 120, right: 16, top: 6, bottom: 6 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                    <XAxis type="number" tick={{ fill: "var(--chart-axis)", fontSize: 11 }} />
                    <YAxis type="category" dataKey="feature" width={115} tick={{ fill: "var(--chart-axis)", fontSize: 11 }} />
                    <Tooltip contentStyle={{ backgroundColor: "var(--tooltip-bg)", borderColor: "var(--tooltip-border)", color: "var(--tooltip-text)" }} />
                    <Bar dataKey="importance" fill="#10b981" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Panel>
          )}

          {sig.length > 0 && (
            <Panel>
              <PanelHeader title="Statistical significance (paired)" subtitle="Paired t-test and Wilcoxon signed-rank vs baseline (rule_based when present)" />
              <div className="overflow-auto">
                <table className="min-w-full text-left text-sm">
                  <thead className="bg-slate-100 text-slate-600 dark:bg-slate-900/70 dark:text-slate-400">
                    <tr>{Object.keys(sig[0]).map((c) => (<th key={c} className="px-3 py-2 font-medium">{c}</th>))}</tr>
                  </thead>
                  <tbody>
                    {sig.map((row: any, idx: number) => (
                      <tr key={idx} className="border-t border-slate-200 dark:border-slate-800">
                        {Object.keys(sig[0]).map((c) => (<td key={c} className="px-3 py-2 font-mono text-sm text-slate-700 dark:text-slate-300">{String(row[c] ?? "-")}</td>))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>
          )}
        </>
      ) : (
        <Panel><EmptyState title={t.experiments.emptyTitle} description={t.experiments.emptyDesc} /></Panel>
      )}

      <Panel>
        <PanelHeader title={t.experiments.historyTitle} subtitle="Persisted runs (DB) with downloadable JSON/CSV artifacts" />
        <div className="overflow-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-100 text-slate-600 dark:bg-slate-900/70 dark:text-slate-400">
              <tr>
                <th className="px-3 py-2 font-medium">Run</th>
                <th className="px-3 py-2 font-medium">Experiment</th>
                <th className="px-3 py-2 font-medium">Building</th>
                <th className="px-3 py-2 font-medium">{t.experiments.seed}</th>
                <th className="px-3 py-2 font-medium">Created</th>
                <th className="px-3 py-2 font-medium">Summary</th>
                <th className="px-3 py-2 font-medium">Artifacts</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((run) => (
                <tr key={run.id} className="cursor-pointer border-t border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-900/40"
                  onClick={() => setActiveRun({ id: run.id, ...run.results, seed: run.seed })}>
                  <td className="px-3 py-2 font-mono text-slate-500">#{run.id}</td>
                  <td className="px-3 py-2 text-slate-800 dark:text-slate-200">{run.experiment_code}</td>
                  <td className="px-3 py-2 text-slate-600 dark:text-slate-400">{run.building_code}</td>
                  <td className="px-3 py-2 font-mono text-slate-600 dark:text-slate-400">{run.seed}</td>
                  <td className="px-3 py-2 text-slate-500 dark:text-slate-400">{run.created_at ? new Date(run.created_at).toLocaleString() : "-"}</td>
                  <td className="px-3 py-2 text-slate-600 dark:text-slate-400">{run.results?.summary || "-"}</td>
                  <td className="px-3 py-2" onClick={(e) => e.stopPropagation()}>
                    <div className="flex gap-2">
                      <a className="text-blue-600 dark:text-blue-400 hover:underline" href={api.getExperimentExportUrl(run.id)}>CSV</a>
                      <a className="text-blue-600 dark:text-blue-400 hover:underline" href={api.getExperimentArtifactUrl(run.id, "json")}>JSON</a>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
}
