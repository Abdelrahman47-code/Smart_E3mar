import { useEffect, useState } from "react";
import { Download, FileText, Printer, RefreshCw } from "lucide-react";
import { api } from "@/lib/api";
import { useApp } from "@/contexts/AppContext";
import { ActionButton, ErrorBanner, Panel, PanelHeader, StatusBadge } from "@/components/ui/Primitives";

export function ReportsPage() {
  const { t } = useApp();
  const [report, setReport] = useState<Record<string, any> | null>(null);
  const [experiments, setExperiments] = useState<Array<Record<string, any>>>([]);
  const [selectedExp, setSelectedExp] = useState<number | "">("");
  const [generated, setGenerated] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const loadReport = async () => {
    setErr(null);
    try {
      const [data, exps] = await Promise.all([api.getReportSummary(), api.listExperiments()]);
      setReport(data);
      setExperiments(exps);
      if (!selectedExp && exps.length > 0) setSelectedExp(exps[0].id);
    } catch (e: any) {
      setErr(e?.message || "Failed to generate report");
    }
  };

  useEffect(() => { loadReport(); }, []);

  const generate = async () => {
    if (!selectedExp) return;
    setErr(null);
    try {
      const r = await api.generateExperimentReport(Number(selectedExp));
      setGenerated(r.report_name);
      window.open(api.getReportFileUrl(r.report_name), "_blank");
    } catch (e: any) {
      setErr(e?.message || "Report generation failed");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-slate-900 dark:text-white">{t.reports.title}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">{t.reports.subtitle}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <ActionButton variant="secondary" onClick={loadReport}><RefreshCw className="h-4 w-4" />Refresh</ActionButton>
          <a href={api.getReportCsvUrl()} download className="inline-flex items-center gap-2 rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"><Download className="h-4 w-4" />CSV</a>
          <a href={api.getFullReportUrl("md")} download className="inline-flex items-center gap-2 rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"><Download className="h-4 w-4" />Markdown (.md)</a>
          <a href={api.getFullReportUrl("html")} download className="inline-flex items-center gap-2 rounded-md border border-emerald-500/40 bg-emerald-600/10 px-3 py-1.5 text-sm font-medium text-emerald-700 hover:bg-emerald-600/20 dark:text-emerald-300"><FileText className="h-4 w-4" />Full Report (HTML)</a>
          <ActionButton
            variant="secondary"
            onClick={() => {
              if (!report) return;
              const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
              const url = URL.createObjectURL(blob);
              const a = document.createElement("a");
              a.href = url;
              a.download = `smart_e3mar_summary_run_${report.run_id ?? "latest"}.json`;
              a.click();
              URL.revokeObjectURL(url);
            }}
            disabled={!report}
          >
            <Download className="h-4 w-4" />JSON
          </ActionButton>
          <ActionButton variant="secondary" onClick={() => window.print()}><Printer className="h-4 w-4" />Print / PDF</ActionButton>
        </div>
      </div>

      {err && <ErrorBanner message={err} />}

      <Panel>
        <PanelHeader title="One-click experiment report (HTML/PDF)" subtitle="Generates a self-contained HTML report with selected experiment results, metrics, and SHAP summary. Open it and use browser Print → Save as PDF." />
        <div className="flex flex-wrap items-center gap-2">
          <select value={selectedExp} onChange={(e) => setSelectedExp(e.target.value ? Number(e.target.value) : "")}
            className="rounded-md border border-borderControl bg-panelElevated px-3 py-1.5 text-sm text-slate-800 dark:text-slate-200 min-w-[320px]">
            <option value="">Select experiment run...</option>
            {experiments.map((ex) => (
              <option key={ex.id} value={ex.id}>#{ex.id} {ex.experiment_code} - {ex.name} ({ex.created_at ? new Date(ex.created_at).toLocaleString() : ""})</option>
            ))}
          </select>
          <ActionButton onClick={generate} disabled={!selectedExp}><FileText className="h-4 w-4" />Generate HTML report</ActionButton>
          {generated && (
            <>
              <a className="text-sm text-blue-600 dark:text-blue-400 hover:underline" href={api.getReportFileUrl(generated)} target="_blank" rel="noreferrer">Open {generated}</a>
              <a className="inline-flex items-center gap-1 rounded-md border border-borderControl bg-panelElevated px-2.5 py-1 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800" href={api.getReportFileUrl(generated)} download={generated}><Download className="h-3.5 w-3.5" />Download</a>
            </>
          )}
        </div>
      </Panel>

      {report && (
        <>
          <Panel
            detail={{
              title: report.report_title || "Operational summary",
              subtitle: `Data source: ${report.data_source_label || "n/a"}`,
              badge: "REPORT",
              metrics: [
                { label: "Cumulative energy", value: `${report.cumulative_energy_kwh ?? "-"} kWh`, tone: "blue" },
                { label: "Cumulative cost", value: `$${report.cumulative_cost_usd ?? "-"}`, tone: "amber" },
                { label: "Cumulative carbon", value: `${report.cumulative_carbon_kg ?? "-"} kgCO2`, tone: "green" },
                { label: "Energy savings", value: report.latest_energy_savings_pct != null ? `${Number(report.latest_energy_savings_pct).toFixed(2)}%` : "-", tone: "green" },
              ],
              details: [
                { label: "Tariff", value: `$${report.tariff_per_kwh ?? "-"}/kWh` },
                { label: "Grid carbon factor", value: `${report.carbon_factor_kg_per_kwh ?? "-"} kg/kWh` },
                { label: "Run ID", value: String(report.run_id ?? "-") },
              ],
            }}
          >
            <PanelHeader title={report.report_title || "Operational summary"} subtitle={`Data source: ${report.data_source_label || 'n/a'}`} />
            <div className="grid grid-cols-2 gap-3 md:grid-cols-5 text-sm">
              <div><div className="text-sm text-slate-500">Cumulative energy</div><div className="font-semibold">{report.cumulative_energy_kwh} kWh</div></div>
              <div><div className="text-sm text-slate-500">Cumulative cost</div><div className="font-semibold">{`$${report.cumulative_cost_usd ?? "-"}`}</div></div>
              <div><div className="text-sm text-slate-500">Cumulative carbon</div><div className="font-semibold">{report.cumulative_carbon_kg ?? "-"} kgCO2</div></div>
              <div><div className="text-sm text-slate-500">Tariff / factor</div><div className="font-semibold">{`$${report.tariff_per_kwh ?? "-"}/kWh`} · {report.carbon_factor_kg_per_kwh ?? "-"} kg/kWh</div></div>
              <div><div className="text-sm text-slate-500">Energy savings</div><div className="font-semibold">{report.latest_energy_savings_pct != null ? `${Number(report.latest_energy_savings_pct).toFixed(2)}%` : "-"}</div></div>
            </div>
          </Panel>

          <Panel>
            <PanelHeader title="Real-time anomaly / waste alerts" subtitle="Latest detected issues from the live simulation state" />
            <div className="space-y-2">
              {(report.anomaly_alerts || []).length === 0 && <div className="text-sm text-slate-500">No active anomaly alerts.</div>}
              {(report.anomaly_alerts || []).map((a: any, i: number) => (
                <div key={i} className={`rounded-md border px-3 py-2 text-sm ${a.severity === 'high' ? 'border-red-300 bg-red-50 text-red-800 dark:bg-red-950/30 dark:text-red-200 dark:border-red-900/60' : 'border-amber-300 bg-amber-50 text-amber-800 dark:bg-amber-950/30 dark:text-amber-200 dark:border-amber-900/60'}`}>
                  <span className="font-semibold uppercase mr-2">[{a.severity}] {a.type}</span>{a.message}
                </div>
              ))}
            </div>
          </Panel>

          <Panel
            detail={{
              title: "Recent experiments",
              subtitle: "Persisted runs; download artifacts from Experiments page",
              badge: "EXPERIMENTS",
              metrics: [{ label: "Runs recorded", value: String((report.experiments || []).length), tone: "blue" }],
              details: (report.experiments || []).slice(0, 6).map((e: any) => ({
                label: `${e.code} · ${e.name}`,
                value: String(e.summary ?? "-"),
              })),
            }}
          >
            <PanelHeader title="Recent experiments" subtitle="Persisted runs; download artifacts from Experiments page." />
            <div className="overflow-auto">
              <table className="min-w-full text-left text-sm">
                <thead className="bg-slate-100 text-slate-600 dark:bg-slate-900/70 dark:text-slate-400"><tr><th className="px-3 py-2">ID</th><th className="px-3 py-2">Code</th><th className="px-3 py-2">Name</th><th className="px-3 py-2">Summary</th></tr></thead>
                <tbody>
                  {(report.experiments || []).map((e: any) => (
                    <tr key={e.id} className="border-t border-slate-200 dark:border-slate-800">
                      <td className="px-3 py-2 font-mono">#{e.id}</td><td className="px-3 py-2">{e.code}</td><td className="px-3 py-2">{e.name}</td><td className="px-3 py-2 text-slate-600 dark:text-slate-400">{e.summary}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>

          <Panel
            detail={{
              title: "Trained model registry (latest)",
              subtitle: "Promoted/registered models with metadata",
              badge: "MODEL REGISTRY",
              metrics: [
                { label: "Registered models", value: String((report.trained_models || []).length), tone: "blue" },
                { label: "Promoted", value: String((report.trained_models || []).filter((m: any) => m.promoted).length), tone: "green" },
              ],
              details: (report.trained_models || []).slice(0, 6).map((m: any) => ({
                label: `#${m.id} ${m.model} (${m.target}, ${m.horizon_minutes}m)`,
                value: `RMSE ${m.metrics?.rmse ?? "-"} · R² ${m.metrics?.r2 ?? "-"}${m.promoted ? " · PROMOTED" : ""}`,
              })),
            }}
          >
            <PanelHeader title="Trained model registry (latest)" subtitle="Promoted/registered models with metadata." />
            <div className="overflow-auto">
              <table className="min-w-full text-left text-sm">
                <thead className="bg-slate-100 text-slate-600 dark:bg-slate-900/70 dark:text-slate-400"><tr><th className="px-3 py-2">ID</th><th className="px-3 py-2">Model</th><th className="px-3 py-2">Target</th><th className="px-3 py-2">Horizon</th><th className="px-3 py-2">Promoted</th><th className="px-3 py-2">RMSE</th><th className="px-3 py-2">R2</th></tr></thead>
                <tbody>
                  {(report.trained_models || []).map((m: any) => (
                    <tr key={m.id} className="border-t border-slate-200 dark:border-slate-800">
                      <td className="px-3 py-2 font-mono">#{m.id}</td><td className="px-3 py-2">{m.model}</td><td className="px-3 py-2">{m.target}</td><td className="px-3 py-2">{m.horizon_min}m</td>
                      <td className="px-3 py-2">{m.promoted ? <StatusBadge tone="green">promoted</StatusBadge> : <span className="text-slate-400">-</span>}</td>
                      <td className="px-3 py-2 font-mono">{m.metrics?.rmse ?? "-"}</td><td className="px-3 py-2 font-mono">{m.metrics?.r2 ?? "-"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </>
      )}
    </div>
  );
}
