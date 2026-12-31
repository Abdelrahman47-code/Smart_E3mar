from __future__ import annotations
from typing import Any, Dict, List
from app.core.config import get_settings

def enrich_row_cost_carbon(row: Dict[str, Any], tariff_per_kwh: float | None = None, carbon_factor: float | None = None) -> Dict[str, Any]:
    settings = get_settings()
    tariff = settings.DEFAULT_TARIFF_PER_KWH if tariff_per_kwh is None else tariff_per_kwh
    factor = settings.GRID_CARBON_KG_PER_KWH if carbon_factor is None else carbon_factor
    out = dict(row)
    for energy_key, cost_key, carbon_key in [
        ("total_energy_kwh", "total_cost_usd", "total_carbon_kg"),
        ("energy_kwh", "cost_usd", "carbon_kg"),
        ("cumulative_energy_kwh", "cumulative_cost_usd", "cumulative_carbon_kg"),
    ]:
        if energy_key in out and isinstance(out[energy_key], (int, float)):
            if cost_key not in out:
                out[cost_key] = round(float(out[energy_key]) * tariff, 4)
            if carbon_key not in out:
                out[carbon_key] = round(float(out[energy_key]) * factor, 4)
    # also electricity_cost_usd may exist; still add carbon
    if "total_energy_kwh" in out and "electricity_cost_usd" in out and "total_carbon_kg" not in out:
        out["total_carbon_kg"] = round(float(out["total_energy_kwh"]) * factor, 4)
    return out

def enrich_rows(rows: List[Dict[str, Any]], tariff_per_kwh: float | None = None, carbon_factor: float | None = None) -> List[Dict[str, Any]]:
    return [enrich_row_cost_carbon(r, tariff_per_kwh, carbon_factor) for r in rows]


def detect_anomalies(state: Dict[str, Any], history: List[Dict[str, Any]] | None = None) -> List[Dict[str, Any]]:
    """Rule-based anomaly/waste/sensor-drift flags for live state/reporting."""
    alerts: List[Dict[str, Any]] = []
    zones = state.get("zones") or []
    total_occ = sum(int(z.get("occupancy", 0) or 0) for z in zones)
    total_energy = float(state.get("total_energy_kwh") or 0.0)
    # comfort violations
    for z in zones:
        t = z.get("current_temp_c")
        occ = int(z.get("occupancy") or 0)
        if t is None:
            continue
        if occ > 0 and (t < 19.5 or t > 25.5):
            alerts.append({"type":"comfort_violation","severity":"high","zone":z.get("zone_code"),"message":f"{z.get('name','zone')}: temp {t}°C outside comfort band while occupied"})
        # HVAC active in empty zone
        if occ == 0 and float(z.get("hvac_power_kw") or 0) > 1.0 and z.get("hvac_mode") in ("cooling","heating"):
            alerts.append({"type":"waste","severity":"medium","zone":z.get("zone_code"),"message":f"{z.get('name','zone')}: HVAC active with zero occupancy"})
        # sensor drift/spike heuristic
        if t < 10 or t > 40:
            alerts.append({"type":"sensor_drift","severity":"high","zone":z.get("zone_code"),"message":f"{z.get('name','zone')}: implausible temperature reading {t}°C (possible sensor drift)"})
        hum = z.get("humidity_pct")
        if hum is not None and (hum < 5 or hum > 95):
            alerts.append({"type":"sensor_drift","severity":"medium","zone":z.get("zone_code"),"message":f"{z.get('name','zone')}: implausible humidity {hum}% (possible sensor fault)"})
    # abnormal consumption vs recent history
    if history:
        recent = [float(h.get("actual_energy_kwh") or h.get("energy_kwh") or 0.0) for h in history[-12:]]
        if len(recent) >= 4:
            mean = sum(recent)/len(recent)
            var = sum((v-mean)**2 for v in recent)/max(1,len(recent)-1)
            std = var**0.5
            if std > 0 and total_energy > mean + 2.5*std and total_energy > mean*1.25:
                alerts.append({"type":"energy_anomaly","severity":"high","zone":None,"message":f"Building energy {total_energy:.2f} kWh is abnormally high vs recent mean {mean:.2f} kWh"})
    # building empty but high load
    if total_occ == 0 and total_energy > 5.0:
        alerts.append({"type":"waste","severity":"medium","zone":None,"message":f"Building unoccupied but energy use is {total_energy:.2f} kWh"})
    # dedupe by message
    seen=set(); uniq=[]
    for a in alerts:
        if a['message'] in seen: continue
        seen.add(a['message']); uniq.append(a)
    return uniq[:20]
