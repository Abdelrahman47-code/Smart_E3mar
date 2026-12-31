import json, csv, math
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.config import get_settings

def _safe_name(s: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in s)[:120]

def persist_experiment_artifact(record_id: int, payload: Dict[str, Any]) -> Dict[str, str]:
    settings = get_settings()
    base = settings.ARTIFACTS_DIR / "experiments"
    base.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    code = _safe_name(str(payload.get("experiment_code", "EXP")))
    stem = f"{code}_run{record_id}_{ts}"
    json_path = base / f"{stem}.json"
    csv_path = base / f"{stem}.csv"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    rows = payload.get("rows") or []
    if isinstance(rows, list) and rows:
        # flatten nested dicts lightly
        flat_rows = []
        for r in rows:
            flat = {}
            for k, v in (r or {}).items():
                if isinstance(v, (dict, list)):
                    flat[k] = json.dumps(v, ensure_ascii=False)
                else:
                    flat[k] = v
            flat_rows.append(flat)
        fieldnames = sorted({k for fr in flat_rows for k in fr.keys()})
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(flat_rows)
    else:
        csv_path.write_text("", encoding="utf-8")
    return {"json_path": str(json_path), "csv_path": str(csv_path)}


def _mean_std_ci(values: List[float]) -> Dict[str, Optional[float]]:
    vals = [float(v) for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))]
    n = len(vals)
    if n == 0:
        return {"mean": None, "std": None, "ci95_low": None, "ci95_high": None, "n": 0}
    mean = sum(vals) / n
    var = sum((v - mean) ** 2 for v in vals) / (n - 1) if n > 1 else 0.0
    std = math.sqrt(var)
    # t critical approx for 95% CI; fallback 1.96 for large n
    t_crit = {1:12.706,2:4.303,3:3.182,4:2.776,5:2.571,6:2.447,7:2.365,8:2.306,9:2.262,10:2.228}.get(n-1, 1.96)
    half = t_crit * std / math.sqrt(n) if n > 1 else 0.0
    return {"mean": round(mean,6), "std": round(std,6), "ci95_low": round(mean-half,6), "ci95_high": round(mean+half,6), "n": n}


def aggregate_multi_seed(per_seed: List[Dict[str, Any]]) -> Dict[str, Any]:
    # group numeric fields by controller/label/model
    groups: Dict[str, Dict[str, List[float]]] = {}
    label_key_candidates = ["controller", "label", "model"]
    for run in per_seed:
        for row in run.get("rows", []) or []:
            label = None
            for k in label_key_candidates:
                if k in row and row[k] is not None:
                    label = str(row[k])
                    break
            if label is None:
                label = "row"
            g = groups.setdefault(label, {})
            for k, v in row.items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    g.setdefault(k, []).append(float(v))
    aggregated = []
    for label, metrics in groups.items():
        item = {"label": label}
        for k, vals in metrics.items():
            item[k] = _mean_std_ci(vals)
        aggregated.append(item)
    return {"aggregated_rows": aggregated, "seed_count": len(per_seed)}


def significance_tests(per_seed: List[Dict[str, Any]], metric: str = "total_energy_kwh") -> List[Dict[str, Any]]:
    # pairwise tests per controller against rule_based baseline when present
    # collect metric by label across seeds
    by_label: Dict[str, List[float]] = {}
    label_key_candidates = ["controller", "label", "model"]
    for run in per_seed:
        for row in run.get("rows", []) or []:
            label = None
            for k in label_key_candidates:
                if k in row and row[k] is not None:
                    label = str(row[k]); break
            if label and metric in row and isinstance(row[metric], (int,float)):
                by_label.setdefault(label, []).append(float(row[metric]))
    baseline_name = "rule_based" if "rule_based" in by_label else (next(iter(by_label)) if by_label else None)
    results = []
    if not baseline_name:
        return results
    base = by_label[baseline_name]
    try:
        from scipy import stats
    except Exception:
        stats = None
    for name, vals in by_label.items():
        if name == baseline_name:
            continue
        n = min(len(base), len(vals))
        if n < 2:
            results.append({"metric": metric, "baseline": baseline_name, "compare_to": name, "n": n, "note": "Not enough paired samples"})
            continue
        b = base[:n]; v = vals[:n]
        entry = {"metric": metric, "baseline": baseline_name, "compare_to": name, "n": n,
                 "baseline_mean": round(sum(b)/n,6), "compare_mean": round(sum(v)/n,6),
                 "delta_mean": round(sum(vv-bb for bb,vv in zip(b,v))/n,6)}
        if stats is not None:
            try:
                t_stat, t_p = stats.ttest_rel(v, b)
                entry["paired_ttest_p"] = None if math.isnan(t_p) else round(float(t_p),6)
                entry["paired_ttest_stat"] = None if math.isnan(t_stat) else round(float(t_stat),6)
            except Exception as e:
                entry["paired_ttest_p"] = None
                entry["paired_ttest_note"] = str(e)
            try:
                if len(v) >= 2 and any(x!=y for x,y in zip(v,b)):
                    w_stat, w_p = stats.wilcoxon(v, b)
                    entry["wilcoxon_p"] = None if math.isnan(w_p) else round(float(w_p),6)
                    entry["wilcoxon_stat"] = None if math.isnan(w_stat) else round(float(w_stat),6)
                else:
                    entry["wilcoxon_p"] = None
                    entry["wilcoxon_note"] = "Differences constant/insufficient"
            except Exception as e:
                entry["wilcoxon_p"] = None
                entry["wilcoxon_note"] = str(e)
        else:
            entry["note"] = "scipy not available"
        results.append(entry)
    return results
