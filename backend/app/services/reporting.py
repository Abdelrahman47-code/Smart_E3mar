from __future__ import annotations
import html, json
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict, List
from app.core.config import get_settings

def _esc(x: Any) -> str:
    return html.escape(str(x))

def generate_experiment_report(experiment: Dict[str, Any], shap_summary: Dict[str, Any] | None = None) -> str:
    settings = get_settings()
    out_dir = settings.ARTIFACTS_DIR / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    code = experiment.get("experiment_code", "EXP")
    run_id = experiment.get("id", "x")
    path = out_dir / f"{code}_run{run_id}_{ts}.html"
    rows: List[Dict[str, Any]] = experiment.get("rows") or []
    cols = list(rows[0].keys()) if rows else []
    # simple bar chart for first numeric metric
    chart_metric = experiment.get("chart_metric")
    x_key = experiment.get("x_key") or "label"
    labels = [str(r.get(x_key, i)) for i,r in enumerate(rows)]
    values = []
    if chart_metric:
        for r in rows:
            v = r.get(chart_metric)
            values.append(float(v) if isinstance(v,(int,float)) else 0.0)
    maxv = max(values) if values else 1.0
    bars = "".join(
        f'<div class="bar-row"><div class="bar-label">{_esc(labels[i])}</div><div class="bar-track"><div class="bar" style="width:{(values[i]/maxv*100 if maxv else 0):.1f}%"></div></div><div class="bar-val">{_esc(values[i])}</div></div>'
        for i in range(len(values))
    )
    table_head = "".join(f"<th>{_esc(c)}</th>" for c in cols)
    table_rows = "".join("<tr>"+"".join(f"<td>{_esc(r.get(c,''))}</td>" for c in cols)+"</tr>" for r in rows)
    shap_block = ""
    if shap_summary and shap_summary.get("global_importance"):
        items = shap_summary["global_importance"][:10]
        m = max((float(i.get("mean_abs_shap",0)) for i in items), default=1.0)
        shap_rows = "".join(
            f'<div class="bar-row"><div class="bar-label">{_esc(i.get("feature"))}</div><div class="bar-track"><div class="bar shap" style="width:{(float(i.get("mean_abs_shap",0))/m*100):.1f}%"></div></div><div class="bar-val">{_esc(i.get("mean_abs_shap"))}</div></div>'
            for i in items
        )
        shap_block = f"<h2>SHAP Summary (top features)</h2><div class='chart'>{shap_rows}</div>"

    sig = experiment.get("significance_tests") or []
    sig_html = ""
    if sig:
        sig_cols = list(sig[0].keys())
        sig_html = "<h2>Significance Tests</h2><table><thead><tr>"+"".join(f"<th>{_esc(c)}</th>" for c in sig_cols)+"</tr></thead><tbody>"+"".join("<tr>"+"".join(f"<td>{_esc(r.get(c,''))}</td>" for c in sig_cols)+"</tr>" for r in sig)+"</tbody></table>"

    html_doc = f"""<!doctype html><html><head><meta charset='utf-8'><title>Smart E3mar Report</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#0f172a}} h1{{margin-bottom:4px}} .muted{{color:#475569}} table{{border-collapse:collapse;width:100%;font-size:12px;margin:12px 0}} th,td{{border:1px solid #cbd5e1;padding:6px;text-align:left;vertical-align:top}} th{{background:#f1f5f9}} .card{{background:#f8fafc;border:1px solid #e2e8f0;padding:12px;border-radius:8px;margin:12px 0}} .chart{{margin:12px 0}} .bar-row{{display:flex;align-items:center;gap:8px;margin:4px 0;font-size:12px}} .bar-label{{width:180px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}} .bar-track{{flex:1;background:#e2e8f0;border-radius:4px;height:14px}} .bar{{background:#2563eb;height:14px;border-radius:4px}} .bar.shap{{background:#059669}} .bar-val{{width:90px;text-align:right;font-family:Consolas,monospace}}</style></head>
<body>
<h1>Smart E3mar Experiment Report</h1>
<div class='muted'>{_esc(code)} (Run #{_esc(run_id)}) — generated { _esc(datetime.now(timezone.utc).isoformat()) }</div>
<div class='card'><strong>Summary</strong><div>{_esc(experiment.get('summary',''))}</div></div>
<h2>Chart ({_esc(chart_metric)})</h2>
<div class='chart'>{bars or '<div class="muted">No chartable metric.</div>'}</div>
{sig_html}
<h2>Results</h2>
<table><thead><tr>{table_head}</tr></thead><tbody>{table_rows}</tbody></table>
{shap_block}
<h2>Config / Metadata</h2>
<pre style='white-space:pre-wrap;font-size:11px;background:#f8fafc;border:1px solid #e2e8f0;padding:10px;border-radius:8px'>{_esc(json.dumps({k:v for k,v in experiment.items() if k not in ('rows','global_importance','local_explanation','summary_points')}, ensure_ascii=False, indent=2, default=str))}</pre>
</body></html>"""
    path.write_text(html_doc, encoding="utf-8")
    return str(path)


def generate_full_research_report(
    summary: Dict[str, Any],
    experiments: List[Dict[str, Any]],
    models: List[Dict[str, Any]],
    fmt: str = "html",
) -> str:
    """Generate a downloadable full operational + research report (HTML or Markdown)."""
    settings = get_settings()
    out_dir = settings.ARTIFACTS_DIR / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ext = "md" if fmt == "md" else "html"
    path = out_dir / f"smart_e3mar_full_report_{ts}.{ext}"
    now = datetime.now(timezone.utc).isoformat()

    if fmt == "md":
        lines = [
            "# Smart E3mar — Full Operational & Research Report",
            f"**Generated:** {now}  ",
            f"**Building:** `{summary.get('building_code', 'n/a')}`  ",
            f"**Data source:** {summary.get('data_source_label', 'n/a')}  ",
            f"**Active controller:** `{summary.get('controller_type', 'n/a')}`  ",
            "",
            "## Live Operational Summary",
            f"- Cumulative energy: **{summary.get('cumulative_energy_kwh', 0)} kWh**",
            f"- Cumulative cost: **\\${summary.get('cumulative_cost_usd', 0)}** (tariff: \\${summary.get('tariff_per_kwh', 0.18)}/kWh)",
            f"- Cumulative carbon: **{summary.get('cumulative_carbon_kg', 0)} kg CO₂** (factor: {summary.get('carbon_factor_kg_per_kwh', 0.42)} kg/kWh)",
            f"- Latest energy savings vs baseline: **{summary.get('latest_energy_savings_pct', 'n/a')}%**",
            f"- Average indoor temp: **{summary.get('avg_indoor_temp_c', 'n/a')} °C**",
            "",
            "## Experiments (Latest Runs)",
            "| Run | Code | Name | Status | Summary |",
            "|---:|---|---|---|---|",
        ]
        for e in experiments:
            lines.append(
                f"| #{e.get('id')} | {e.get('experiment_code')} | {e.get('name')} | {e.get('status')} | {str(e.get('summary') or '').replace('|', '/')} |"
            )
        lines += [
            "",
            "## Trained Models (Latest)",
            "| ID | Model | Target | Horizon | Promoted | RMSE | R² |",
            "|---:|---|---|---:|---|---:|---:|",
        ]
        for m in models:
            met = m.get("metrics") or {}
            lines.append(
                f"| #{m.get('id')} | {m.get('model')} | {m.get('target')} | {m.get('horizon_min')}m | {'Yes' if m.get('promoted') else 'No'} | {met.get('rmse', '-')} | {met.get('r2', '-')} |"
            )
        path.write_text("\n".join(lines), encoding="utf-8")
        return str(path)

    exp_rows = "".join(
        f"<tr><td>#{_esc(e.get('id'))}</td><td><strong>{_esc(e.get('experiment_code'))}</strong></td>"
        f"<td>{_esc(e.get('name'))}</td><td>{_esc(e.get('status'))}</td><td>{_esc(e.get('summary') or '-')}</td></tr>"
        for e in experiments
    )
    model_rows = "".join(
        f"<tr><td>#{_esc(m.get('id'))}</td><td>{_esc(m.get('model'))}</td><td>{_esc(m.get('target'))}</td>"
        f"<td>{_esc(m.get('horizon_min'))}m</td><td>{'Promoted' if m.get('promoted') else '-'}</td>"
        f"<td>{_esc((m.get('metrics') or {}).get('rmse', '-'))}</td><td>{_esc((m.get('metrics') or {}).get('r2', '-'))}</td></tr>"
        for m in models
    )
    html_doc = f"""<!doctype html><html><head><meta charset='utf-8'><title>Smart E3mar — Full Research Report</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:28px;color:#0f172a}}
.hdr{{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #16a34a;padding-bottom:12px;margin-bottom:18px}}
.brand{{font-size:24px;font-weight:800;color:#0f2b4c}} .brand span{{color:#22a034}}
.muted{{color:#475569;font-size:12px}}
.kpis{{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:14px 0}}
.kpi{{background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px}}
.kpi .lbl{{font-size:11px;color:#64748b}} .kpi .val{{font-size:16px;font-weight:700;margin-top:4px}}
table{{border-collapse:collapse;width:100%;font-size:12px;margin:12px 0}}
th,td{{border:1px solid #cbd5e1;padding:7px;text-align:left;vertical-align:top}}
th{{background:#f1f5f9}} h2{{margin-top:22px;color:#0f2b4c}}
@media print{{body{{margin:14px}}}}</style></head><body>
<div class='hdr'><div><div class='brand'>Smart <span>E3mar</span></div>
<div class='muted'>Explainable, Transferable AI Framework for Smart-Building Energy Optimization</div></div>
<div class='muted' style='text-align:right'>Generated: {_esc(now)}<br>Building: {_esc(summary.get('building_code', 'n/a'))}<br>Controller: {_esc(summary.get('controller_type', 'n/a'))}</div></div>
<div class='kpis'>
<div class='kpi'><div class='lbl'>Cumulative Energy</div><div class='val'>{_esc(summary.get('cumulative_energy_kwh', 0))} kWh</div></div>
<div class='kpi'><div class='lbl'>Cumulative Cost</div><div class='val'>${_esc(summary.get('cumulative_cost_usd', 0))}</div></div>
<div class='kpi'><div class='lbl'>Carbon Footprint</div><div class='val'>{_esc(summary.get('cumulative_carbon_kg', 0))} kg CO₂</div></div>
<div class='kpi'><div class='lbl'>Energy Savings</div><div class='val'>{_esc(summary.get('latest_energy_savings_pct', '-'))}%</div></div>
<div class='kpi'><div class='lbl'>Avg Indoor Temp</div><div class='val'>{_esc(summary.get('avg_indoor_temp_c', '-'))} °C</div></div>
</div>
<p class='muted'>Data source: {_esc(summary.get('data_source_label', 'n/a'))} · Tariff: ${_esc(summary.get('tariff_per_kwh', 0.18))}/kWh · Carbon factor: {_esc(summary.get('carbon_factor_kg_per_kwh', 0.42))} kg/kWh</p>
<h2>Experiments & Evaluation Runs ({len(experiments)})</h2>
<table><thead><tr><th>Run</th><th>Code</th><th>Name</th><th>Status</th><th>Summary</th></tr></thead><tbody>{exp_rows}</tbody></table>
<h2>Trained Model Registry ({len(models)})</h2>
<table><thead><tr><th>ID</th><th>Model</th><th>Target</th><th>Horizon</th><th>Status</th><th>RMSE</th><th>R²</th></tr></thead><tbody>{model_rows}</tbody></table>
<p class='muted' style='margin-top:20px'>Use your browser's Print → Save as PDF to export this report as a formatted PDF document.</p>
</body></html>"""
    path.write_text(html_doc, encoding="utf-8")
    return str(path)
