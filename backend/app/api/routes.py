"""FastAPI REST & WebSocket API routes for Smart E3mar."""

import csv
import json
import io
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.explainability.explainer import compute_shap_explanation
from app.experiments.runner import EXPERIMENT_CATALOG, run_experiment
from app.models.entities import (
    Building,
    ControlDecisionRecord,
    ExperimentRun,
    TelemetryRecord,
    TrainedModelRecord,
)
from app.services.analytics import enrich_rows, detect_anomalies
from app.services.experiment_artifacts import persist_experiment_artifact, aggregate_multi_seed, significance_tests
from app.services.reporting import generate_experiment_report, generate_full_research_report
from app.optimization.controllers import RLController, get_controller
from app.prediction.bdg2 import dataset_sample as bdg2_sample, dataset_summary as bdg2_summary
from app.prediction.smartliving import dataset_sample as smartliving_sample, dataset_summary as smartliving_summary
from app.prediction.pipeline import FEATURE_DOCS, forecast_from_artifact, train_and_evaluate_models
from app.schemas.contracts import (
    BuildingGenerateRequest,
    BuildingOut,
    ExperimentRunRequest,
    ForecastRequest,
    OptimizationRecommendRequest,
    SimulationControlRequest,
    TrainPredictionRequest,
    ZoneGeometry,
    ZoneSummary,
    WhatIfRequest,
)
from app.services.seed_db import building_to_sim_config
from app.services.simulation_service import orchestrator
from app.simulation.boptest import BOPTESTAdapter
from app.simulation.local_rc import LocalThermalSimulator
from app.websocket.manager import ws_manager

router = APIRouter()


@router.get("/health")
def health_check() -> Dict[str, Any]:
    settings = get_settings()
    local_meta = LocalThermalSimulator().get_metadata()
    boptest_meta = BOPTESTAdapter().get_metadata()
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "database_mode": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
        "simulators": {
            "local_rc_demo": local_meta.__dict__,
            "boptest": boptest_meta.__dict__,
        },
        "grid_carbon_kg_per_kwh": settings.GRID_CARBON_KG_PER_KWH,
        "default_tariff_per_kwh": settings.DEFAULT_TARIFF_PER_KWH,
    }


@router.get("/buildings", response_model=List[BuildingOut])
def list_buildings(db: Session = Depends(get_db)) -> List[BuildingOut]:
    buildings = db.query(Building).order_by(Building.id.asc()).all()
    out: List[BuildingOut] = []
    for b in buildings:
        zones = [
            ZoneSummary(
                code=z.code,
                name=z.name,
                floor=z.floor,
                zone_type=z.zone_type,
                area_m2=z.area_m2,
                max_occupancy=z.max_occupancy,
                geometry=ZoneGeometry(**z.geometry_json),
            )
            for z in b.zones
        ]
        out.append(
            BuildingOut(
                id=b.id,
                code=b.code,
                name=b.name,
                description=b.description,
                floors=b.floors,
                total_area_m2=b.total_area_m2,
                climate_zone=b.climate_zone,
                is_unseen_test=b.is_unseen_test,
                config_json=b.config_json,
                zones=zones,
            )
        )
    return out


@router.post("/buildings/generate", response_model=BuildingOut)
def generate_building(req: BuildingGenerateRequest, db: Session = Depends(get_db)) -> BuildingOut:
    """Create a custom parametric building and persist its 3D zones & RC thermal parameters."""
    from app.models.entities import Zone
    from app.simulation.building_configs import generate_parametric_building
    import re

    base_slug = re.sub(r"[^a-z0-9]+", "_", req.name.strip().lower()).strip("_")[:26] or "custom_bldg"
    code = base_slug
    idx = 2
    while db.query(Building).filter(Building.code == code).first() is not None:
        code = f"{base_slug}_{idx}"
        idx += 1

    b_cfg = generate_parametric_building(
        name=req.name,
        floors=req.floors,
        rooms_per_floor=req.rooms_per_floor,
        total_area_m2=req.total_area_m2,
        floor_height=req.floor_height,
        climate_zone=req.climate_zone,
        glazing_u_value=req.glazing_u_value,
        occupancy_density_m2_per_person=req.occupancy_density_m2_per_person,
        is_unseen_test=req.is_unseen_test,
        code=code,
    )

    building = Building(
        code=b_cfg["code"],
        name=b_cfg["name"],
        description=b_cfg["description"],
        floors=b_cfg["floors"],
        total_area_m2=b_cfg["total_area_m2"],
        climate_zone=b_cfg["climate_zone"],
        is_unseen_test=b_cfg["is_unseen_test"],
        config_json=b_cfg["config_json"],
    )
    db.add(building)
    db.flush()

    for z_cfg in b_cfg["zones"]:
        db.add(
            Zone(
                building_id=building.id,
                code=z_cfg["code"],
                name=z_cfg["name"],
                floor=z_cfg["floor"],
                zone_type=z_cfg["zone_type"],
                area_m2=z_cfg["area_m2"],
                max_occupancy=z_cfg["max_occupancy"],
                thermal_capacitance_kj_k=z_cfg["thermal_capacitance_kj_k"],
                thermal_resistance_k_kw=z_cfg["thermal_resistance_k_kw"],
                geometry_json=z_cfg["geometry_json"],
            )
        )
    db.commit()
    db.refresh(building)

    zones = [
        ZoneSummary(
            code=z.code,
            name=z.name,
            floor=z.floor,
            zone_type=z.zone_type,
            area_m2=z.area_m2,
            max_occupancy=z.max_occupancy,
            geometry=ZoneGeometry(**z.geometry_json),
        )
        for z in building.zones
    ]
    return BuildingOut(
        id=building.id,
        code=building.code,
        name=building.name,
        description=building.description,
        floors=building.floors,
        total_area_m2=building.total_area_m2,
        climate_zone=building.climate_zone,
        is_unseen_test=building.is_unseen_test,
        config_json=building.config_json,
        zones=zones,
    )


@router.delete("/buildings/{building_code}")
def delete_custom_building(building_code: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Delete a user-created custom building (built-in benchmark buildings are protected)."""
    if building_code in ("nexus_hq", "meridian_annex"):
        raise HTTPException(status_code=400, detail="Built-in benchmark buildings cannot be deleted.")
    b = db.query(Building).filter(Building.code == building_code).first()
    if not b:
        raise HTTPException(status_code=404, detail="Building not found.")
    db.delete(b)
    db.commit()
    return {"status": "deleted", "code": building_code}


@router.get("/dashboard/summary")
async def get_dashboard_summary(
    building_code: str = Query(default="nexus_hq"),
    limit: int = Query(default=48, ge=8, le=192),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    state = await orchestrator.get_current_state()
    if building_code != state.building_code:
        state = await orchestrator.update_config(building_code=building_code)

    building = db.query(Building).filter(Building.code == building_code).first()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")

    # Aggregate historical telemetry from current run
    agg_rows = (
        db.query(TelemetryRecord)
        .filter(TelemetryRecord.run_id == state.run_id, TelemetryRecord.zone_code.is_(None))
        .order_by(TelemetryRecord.step_index.desc())
        .limit(limit)
        .all()
    )
    agg_rows = list(reversed(agg_rows))

    history = [
        {
            "step": r.step_index,
            "time": r.sim_time_iso[11:16],
            "sim_time_iso": r.sim_time_iso,
            "actual_energy_kwh": r.energy_kwh,
            "predicted_energy_kwh": r.predicted_energy_kwh,
            "indoor_temp_c": r.indoor_temp_c,
            "outdoor_temp_c": r.outdoor_temp_c,
            "occupancy": r.occupancy,
        }
        for r in agg_rows
    ]

    floor_map: Dict[int, Dict[str, Any]] = {}
    for z in state.zones:
        bucket = floor_map.setdefault(z.floor, {"floor": f"Floor {z.floor}", "energy_kwh": 0.0, "avg_temp_c": 0.0, "count": 0, "occupancy": 0})
        bucket["energy_kwh"] = round(bucket["energy_kwh"] + z.energy_kwh, 3)
        bucket["avg_temp_c"] += z.current_temp_c
        bucket["occupancy"] += z.occupancy
        bucket["count"] += 1

    by_floor = [
        {
            "floor": v["floor"],
            "energy_kwh": v["energy_kwh"],
            "avg_temp_c": round(v["avg_temp_c"] / max(1, v["count"]), 2),
            "occupancy": v["occupancy"],
        }
        for _, v in sorted(floor_map.items())
    ]

    by_zone = sorted(
        [
            {
                "zone_code": z.zone_code,
                "name": z.name,
                "floor": z.floor,
                "energy_kwh": z.energy_kwh,
                "temp_c": z.current_temp_c,
                "occupancy": z.occupancy,
            }
            for z in state.zones
        ],
        key=lambda x: x["energy_kwh"],
        reverse=True,
    )

    # Hourly pattern aggregated from recorded telemetry
    hour_buckets: Dict[int, List[float]] = {}
    for r in agg_rows:
        hr = int(r.sim_time_iso[11:13])
        hour_buckets.setdefault(hr, []).append(r.energy_kwh)
    daily_pattern = [
        {"hour": f"{hr:02d}:00", "avg_energy_kwh": round(sum(vals) / len(vals), 3)}
        for hr, vals in sorted(hour_buckets.items())
    ]

    max_occ = sum(z.max_occupancy for z in state.zones)
    return {
        "building_code": building.code,
        "building_name": building.name,
        "data_source_label": state.data_source_label,
        "current_energy_kwh": state.total_energy_kwh,
        "predicted_energy_kwh": state.predicted_next_energy_kwh,
        "baseline_energy_kwh": state.baseline_energy_kwh,
        "energy_savings_pct": state.energy_savings_pct,
        "avg_indoor_temp_c": state.avg_indoor_temp_c,
        "total_occupancy": state.total_occupancy,
        "max_occupancy": max_occ,
        "hvac_status": state.hvac_operational_status,
        "optimization_mode": state.controller_type,
        "history": history,
        "by_floor": by_floor,
        "by_zone": by_zone,
        "daily_pattern": daily_pattern,
    }


@router.get("/zones/{zone_code}/history")
async def get_zone_history(
    zone_code: str,
    limit: int = Query(default=24, ge=4, le=96),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    state = await orchestrator.get_current_state()
    rows = (
        db.query(TelemetryRecord)
        .filter(TelemetryRecord.run_id == state.run_id, TelemetryRecord.zone_code == zone_code)
        .order_by(TelemetryRecord.step_index.desc())
        .limit(limit)
        .all()
    )
    rows = list(reversed(rows))
    return {
        "zone_code": zone_code,
        "history": [
            {
                "time": r.sim_time_iso[11:16],
                "temp_c": r.indoor_temp_c,
                "predicted_temp_c": r.predicted_temp_c,
                "energy_kwh": r.energy_kwh,
                "occupancy": r.occupancy,
                "setpoint_c": r.setpoint_c,
            }
            for r in rows
        ],
    }


# ---------------- Simulation Lifecycle ----------------
@router.get("/simulation/state")
async def get_simulation_state():
    return await orchestrator.get_current_state()


@router.post("/simulation/start")
async def start_simulation():
    return await orchestrator.start()


@router.post("/simulation/pause")
async def pause_simulation():
    return await orchestrator.pause()


@router.post("/simulation/resume")
async def resume_simulation():
    return await orchestrator.resume()


@router.post("/simulation/reset")
async def reset_simulation():
    return await orchestrator.reset()


@router.post("/simulation/step")
async def step_simulation():
    return await orchestrator.step_once()


@router.patch("/simulation/config")
async def configure_simulation(req: SimulationControlRequest):
    return await orchestrator.update_config(
        building_code=req.building_code,
        simulator_type=req.simulator_type,
        scenario=req.scenario,
        controller_type=req.controller_type,
        speed=req.speed,
        occupancy_multiplier=req.occupancy_multiplier,
        manual_setpoint_c=req.manual_setpoint_c,
        seed=req.seed,
        tariff_per_kwh=req.tariff_per_kwh,
        carbon_factor_kg_per_kwh=req.carbon_factor_kg_per_kwh,
        comfort_min_c=req.comfort_min_c,
        comfort_max_c=req.comfort_max_c,
    )


# ---------------- Predictive AI ----------------
@router.get("/prediction/features")
def get_feature_documentation() -> Dict[str, str]:
    return FEATURE_DOCS


@router.get("/prediction/models")
def list_trained_models(
    building_code: Optional[str] = None,
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    q = db.query(TrainedModelRecord)
    if building_code:
        q = q.filter(TrainedModelRecord.building_code == building_code)
    records = q.order_by(TrainedModelRecord.is_promoted.desc(), TrainedModelRecord.id.desc()).all()
    return [
        {
            "id": r.id,
            "building_code": r.building_code,
            "target": r.target,
            "horizon_minutes": r.horizon_minutes,
            "model_type": r.model_type,
            "dataset_source": r.dataset_source,
            "seed": r.seed,
            "train_samples": r.train_samples,
            "val_samples": r.val_samples,
            "test_samples": r.test_samples,
            "metrics": r.metrics_json,
            "feature_names": r.feature_names_json,
            "artifact_path": r.artifact_path,
            "is_promoted": bool(getattr(r, "is_promoted", False)),
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]


@router.post("/prediction/models/{model_id}/promote")
def promote_model(model_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    rec = db.query(TrainedModelRecord).filter(TrainedModelRecord.id == model_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Model not found")
    # demote others in same scope (building+target+horizon)
    peers = db.query(TrainedModelRecord).filter(
        TrainedModelRecord.building_code == rec.building_code,
        TrainedModelRecord.target == rec.target,
        TrainedModelRecord.horizon_minutes == rec.horizon_minutes,
    ).all()
    for p in peers:
        p.is_promoted = (p.id == rec.id)
    db.commit()
    return {"status": "ok", "promoted_model_id": rec.id}


@router.post("/prediction/models/{model_id}/rollback")
def rollback_model(model_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    rec = db.query(TrainedModelRecord).filter(TrainedModelRecord.id == model_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Model not found")
    rec.is_promoted = False
    db.commit()
    # pick latest remaining promoted? none -> clear state
    return {"status": "ok", "rolled_back_model_id": rec.id}


@router.post("/prediction/train")
def train_prediction_models(req: TrainPredictionRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    building = db.query(Building).filter(Building.code == req.building_code).first()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")
    b_cfg = building_to_sim_config(building)

    trained = train_and_evaluate_models(
        building_config=b_cfg,
        target=req.target,
        horizon_minutes=req.horizon_minutes,
        model_types=req.model_types,
        days=req.days,
        seed=req.seed,
    )

    saved_ids: List[int] = []
    for item in trained:
        rec = TrainedModelRecord(
            building_code=item["building_code"],
            target=item["target"],
            horizon_minutes=item["horizon_minutes"],
            model_type=item["model_type"],
            dataset_source=item["dataset_source"],
            seed=item["seed"],
            train_samples=item["train_samples"],
            val_samples=item["val_samples"],
            test_samples=item["test_samples"],
            metrics_json=item["metrics"],
            feature_names_json=item["feature_names"],
            artifact_path=item["artifact_path"],
        )
        db.add(rec)
        db.flush()
        item["model_id"] = rec.id
        saved_ids.append(rec.id)
    db.commit()

    return {"trained_count": len(trained), "model_ids": saved_ids, "results": trained}


@router.post("/prediction/forecast")
async def run_forecast(req: ForecastRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    q = db.query(TrainedModelRecord).filter(
        TrainedModelRecord.building_code == req.building_code,
        TrainedModelRecord.target == req.target,
    )
    if req.model_id:
        q = q.filter(TrainedModelRecord.id == req.model_id)
    else:
        q = q.filter(TrainedModelRecord.horizon_minutes == req.horizon_minutes)

    rec = q.order_by(TrainedModelRecord.id.desc()).first()
    if rec is None:
        raise HTTPException(
            status_code=404,
            detail="No trained model found for this building/target/horizon. Train candidate models first.",
        )

    await orchestrator.get_current_state()
    history = orchestrator._recent_building_history  # noqa: SLF001
    if len(history) < 6:
        raise HTTPException(status_code=400, detail="Insufficient telemetry history; step simulation first.")

    fc = forecast_from_artifact(rec.artifact_path, history)

    import json
    from pathlib import Path
    preview_path = Path(rec.artifact_path + ".preview.json")
    preview = json.loads(preview_path.read_text(encoding="utf-8")) if preview_path.exists() else []

    return {
        "model_id": rec.id,
        "model_type": rec.model_type,
        "target": rec.target,
        "horizon_minutes": rec.horizon_minutes,
        "metrics": rec.metrics_json,
        "forecast": fc,
        "test_actual_vs_predicted": preview,
        "dataset_source": rec.dataset_source,
    }


# ---------------- Prescriptive AI Optimization ----------------
@router.post("/optimization/recommend")
async def recommend_optimization(req: OptimizationRecommendRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    state = await orchestrator.get_current_state()
    if state.building_code != req.building_code:
        state = await orchestrator.update_config(building_code=req.building_code)

    sim_state = orchestrator._sim.get_state()  # noqa: SLF001
    ctrl = get_controller(req.controller_type)
    decisions = ctrl.decide(sim_state, orchestrator._building_config)  # noqa: SLF001

    items = []
    for code, dec in decisions.items():
        if req.zone_code and code != req.zone_code:
            continue
        items.append({
            "zone_code": code,
            "controller_type": dec.controller_type,
            "recommended_setpoint_c": dec.action.setpoint_c,
            "hvac_mode": dec.action.hvac_mode,
            "expected_energy_kwh": dec.expected_energy_kwh,
            "expected_savings_pct": dec.expected_savings_pct,
            "expected_comfort_impact": dec.expected_comfort_impact,
            "explanation": dec.explanation,
        })

    return {
        "building_code": state.building_code,
        "controller_type": req.controller_type,
        "note": "Predicted savings are RC model estimates prior to closed-loop simulator verification.",
        "recommendations": items,
    }


@router.post("/optimization/train-rl")
def train_rl_agent(timesteps: int = Query(default=4096, ge=1024, le=20000), seed: int = 42) -> Dict[str, Any]:
    rl = RLController()
    return rl.train_ppo(total_timesteps=timesteps, seed=seed)


# ---------------- Explainable AI ----------------
@router.get("/explainability/shap")
def explain_prediction_shap(
    model_id: Optional[int] = None,
    sample_index: int = -1,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    q = db.query(TrainedModelRecord)
    if model_id:
        rec = q.filter(TrainedModelRecord.id == model_id).first()
    else:
        rec = q.filter(TrainedModelRecord.model_type.in_(["xgboost", "random_forest", "linear_regression"])).order_by(
            TrainedModelRecord.id.desc()
        ).first()
    if not rec:
        raise HTTPException(status_code=404, detail="No trained tabular model found. Train a prediction model first.")

    shap_data = compute_shap_explanation(rec.artifact_path, sample_index=sample_index)
    return {
        "model_id": rec.id,
        "model_type": rec.model_type,
        "target": rec.target,
        "horizon_minutes": rec.horizon_minutes,
        **shap_data,
    }


@router.get("/explainability/decisions")
async def explain_control_decisions(limit: int = Query(default=12, ge=1, le=50), db: Session = Depends(get_db)) -> Dict[str, Any]:
    state = await orchestrator.get_current_state()
    records = (
        db.query(ControlDecisionRecord)
        .filter(ControlDecisionRecord.run_id == state.run_id)
        .order_by(ControlDecisionRecord.id.desc())
        .limit(limit)
        .all()
    )
    return {
        "run_id": state.run_id,
        "controller_type": state.controller_type,
        "decision_note": (
            "Control decision explanations show observed conditions, short-term thermal forecast, "
            "selected HVAC action, objective benefits, and comfort/energy trade-offs."
        ),
        "decisions": [
            {
                "id": r.id,
                "step_index": r.step_index,
                "sim_time_iso": r.sim_time_iso,
                "zone_code": r.zone_code,
                "controller_type": r.controller_type,
                "recommended_setpoint_c": r.recommended_setpoint_c,
                "hvac_mode": r.hvac_mode,
                "expected_energy_kwh": r.expected_energy_kwh,
                "expected_savings_pct": r.expected_savings_pct,
                "expected_comfort_impact": r.expected_comfort_impact,
                "explanation": r.explanation_json,
            }
            for r in records
        ],
    }


# ---------------- Real Datasets ----------------
@router.get("/datasets/bdg2/summary")
def get_bdg2_summary(
    max_buildings_per_site: int = Query(default=4, ge=1, le=12),
) -> Dict[str, Any]:
    """Describe the prepared BDG2 hourly panel without running a benchmark."""
    try:
        return bdg2_summary(max_buildings_per_site=max_buildings_per_site)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/datasets/bdg2/sample")
def get_bdg2_sample(
    limit: int = Query(default=200, ge=1, le=2000),
    max_buildings_per_site: int = Query(default=4, ge=1, le=12),
) -> Dict[str, Any]:
    """Return a deterministic sample of causal BDG2 hourly features."""
    try:
        rows = bdg2_sample(limit=limit, max_buildings_per_site=max_buildings_per_site)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"count": len(rows), "rows": rows}


@router.get("/datasets/smartliving/summary")
def get_smartliving_summary() -> Dict[str, Any]:
    """Describe the prepared SmartLivingEPC hourly sensor panel."""
    try:
        return smartliving_summary()
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/datasets/smartliving/sample")
def get_smartliving_sample(limit: int = Query(default=200, ge=1, le=2000)) -> Dict[str, Any]:
    """Return a deterministic sample of SmartLivingEPC hourly features."""
    try:
        rows = smartliving_sample(limit=limit)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"count": len(rows), "rows": rows}


# ---------------- Experiments & Research Evaluation ----------------
@router.get("/experiments/catalog")
def get_experiment_catalog() -> Dict[str, Dict[str, str]]:
    return EXPERIMENT_CATALOG


@router.get("/experiments")
def list_experiments(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    runs = db.query(ExperimentRun).order_by(ExperimentRun.id.desc()).all()
    return [
        {
            "id": r.id,
            "experiment_code": r.experiment_code,
            "name": r.name,
            "building_code": r.building_code,
            "seed": r.seed,
            "status": r.status,
            "config": r.config_json,
            "results": r.results_json,
            "artifact_path": r.artifact_path,
            "artifact_json_path": (r.results_json or {}).get("artifact_json_path"),
            "artifact_csv_path": (r.results_json or {}).get("artifact_csv_path"),
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in runs
    ]


@router.post("/experiments/run")
def execute_experiment(req: ExperimentRunRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    primary = db.query(Building).filter(Building.code == req.building_code).first()
    unseen = db.query(Building).filter(Building.code == req.unseen_building_code).first()
    if not primary or not unseen:
        raise HTTPException(status_code=404, detail="Primary or unseen test building not found.")

    seeds = req.seeds if req.seeds else [req.seed]
    # de-dup while preserving order
    seen=set(); norm_seeds=[]
    for sd in seeds:
        if sd not in seen:
            norm_seeds.append(int(sd)); seen.add(sd)
    seeds = norm_seeds[:10]  # safety cap

    per_seed = []
    for sd in seeds:
        res = run_experiment(
            experiment_code=req.experiment_code,
            primary_building=building_to_sim_config(primary),
            unseen_building=building_to_sim_config(unseen),
            steps=req.steps,
            seed=sd,
            horizon_hours=req.horizon_hours,
        )
        res["seed"] = sd
        res["rows"] = enrich_rows(res.get("rows", []), tariff_per_kwh=req.tariff_per_kwh, carbon_factor=req.carbon_factor_kg_per_kwh)
        # also enrich top-level totals if present
        res = enrich_rows([res], tariff_per_kwh=req.tariff_per_kwh, carbon_factor=req.carbon_factor_kg_per_kwh)[0]
        per_seed.append(res)

    if len(per_seed) == 1:
        combined = dict(per_seed[0])
        combined["seeds"] = seeds
        combined["multi_seed"] = False
    else:
        base = dict(per_seed[0])
        agg = aggregate_multi_seed(per_seed)
        # significance on common controller metric
        metric = base.get("chart_metric") or "total_energy_kwh"
        sig = significance_tests(per_seed, metric=metric if metric in (per_seed[0].get("rows")[0].keys() if per_seed[0].get("rows") else []) else "total_energy_kwh")
        # also try common metrics
        if not sig:
            for m in ["total_energy_kwh", "rmse", "comfort_violation_hours", "total_cost_usd"]:
                sig = significance_tests(per_seed, metric=m)
                if sig: break
        base_rows = base.get("rows", [])
        # attach mean/std/ci into rows by label
        stats_by_label = {r.get("label"): r for r in agg.get("aggregated_rows", [])}
        merged_rows = []
        label_key = "controller" if base_rows and "controller" in base_rows[0] else ("label" if base_rows and "label" in base_rows[0] else ("model" if base_rows and "model" in base_rows[0] else None))
        for row in base_rows:
            label = str(row.get(label_key)) if label_key else None
            st = stats_by_label.get(label, {})
            nr = dict(row)
            if st:
                for k,v in st.items():
                    if k == "label": continue
                    if isinstance(v, dict) and "mean" in v:
                        nr[f"{k}_mean"] = v["mean"]
                        nr[f"{k}_std"] = v["std"]
                        nr[f"{k}_ci95_low"] = v["ci95_low"]
                        nr[f"{k}_ci95_high"] = v["ci95_high"]
            merged_rows.append(nr)
        combined = {
            **base,
            "rows": merged_rows,
            "per_seed_runs": per_seed,
            "aggregated": agg,
            "significance_tests": sig,
            "seeds": seeds,
            "seed": seeds[0],
            "multi_seed": True,
            "summary": (base.get("summary","") + f" | Multi-seed n={len(seeds)} seeds={seeds}. Mean±std/95%CI reported.").strip(),
        }

    rec = ExperimentRun(
        experiment_code=req.experiment_code,
        name=combined.get("name", req.experiment_code),
        building_code=req.building_code,
        seed=seeds[0],
        status=str(combined.get("status", "completed")),
        config_json=req.model_dump(),
        results_json=combined,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    artifact = persist_experiment_artifact(rec.id, {"id": rec.id, **combined})
    rec.artifact_path = artifact["json_path"]
    # also store artifact meta inside results for UI
    combined["artifact_json_path"] = artifact["json_path"]
    combined["artifact_csv_path"] = artifact["csv_path"]
    rec.results_json = combined
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, **combined}


@router.get("/experiments/{experiment_id}/export")
def export_experiment_csv(experiment_id: int, db: Session = Depends(get_db)):
    rec = db.query(ExperimentRun).filter(ExperimentRun.id == experiment_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Experiment run not found")
    rows = (rec.results_json or {}).get("rows", [])
    buf = io.StringIO()
    if rows:
        # union of keys
        fieldnames = sorted({k for row in rows for k in row.keys()})
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v,(dict,list)) else v) for k,v in row.items()})
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={rec.experiment_code}_run_{rec.id}.csv"},
    )


@router.get("/experiments/{experiment_id}/artifact")
def download_experiment_artifact(experiment_id: int, kind: str = Query(default="json", pattern="^(json|csv)$"), db: Session = Depends(get_db)):
    from fastapi.responses import FileResponse
    rec = db.query(ExperimentRun).filter(ExperimentRun.id == experiment_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Experiment run not found")
    res = rec.results_json or {}
    path = res.get(f"artifact_{kind}_path") or (rec.artifact_path if kind == "json" else None)
    if not path or not Path(path).exists():
        # regenerate on demand
        artifact = persist_experiment_artifact(rec.id, {"id": rec.id, **res})
        path = artifact[f"{kind}_path"]
        res[f"artifact_{kind}_path"] = path
        rec.results_json = res
        if kind == "json":
            rec.artifact_path = artifact["json_path"]
        db.commit()
    return FileResponse(path, filename=Path(path).name)


@router.post("/experiments/{experiment_id}/report")
def generate_experiment_report_endpoint(experiment_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    rec = db.query(ExperimentRun).filter(ExperimentRun.id == experiment_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Experiment run not found")
    # try to attach shap summary if a tabular model exists
    shap_summary = None
    model = db.query(TrainedModelRecord).filter(TrainedModelRecord.model_type.in_(["xgboost","random_forest","linear_regression"])).order_by(TrainedModelRecord.id.desc()).first()
    if model:
        try:
            shap_summary = compute_shap_explanation(model.artifact_path)
        except Exception:
            shap_summary = None
    path = generate_experiment_report({"id": rec.id, **(rec.results_json or {}), "experiment_code": rec.experiment_code}, shap_summary=shap_summary)
    return {"report_path": path, "report_name": Path(path).name}


@router.get("/reports/research-report")
async def download_full_research_report(
    format: str = Query(default="html", pattern="^(html|md)$"),
    db: Session = Depends(get_db),
):
    """Generate and download a complete Smart E3mar HTML (print-to-PDF) or Markdown report."""
    from fastapi.responses import FileResponse
    state = await orchestrator.get_current_state()
    models = db.query(TrainedModelRecord).order_by(TrainedModelRecord.id.desc()).limit(25).all()
    experiments = db.query(ExperimentRun).order_by(ExperimentRun.id.desc()).limit(35).all()
    agg_rows = (
        db.query(TelemetryRecord)
        .filter(TelemetryRecord.run_id == state.run_id, TelemetryRecord.zone_code.is_(None))
        .all()
    )
    total_kwh = round(sum(r.energy_kwh for r in agg_rows), 2)
    summary = {
        "building_code": state.building_code,
        "data_source_label": state.data_source_label,
        "controller_type": state.controller_type,
        "cumulative_energy_kwh": total_kwh,
        "cumulative_cost_usd": round(total_kwh * state.electricity_price_per_kwh, 4),
        "cumulative_carbon_kg": round(total_kwh * state.grid_carbon_kg_per_kwh, 4),
        "tariff_per_kwh": state.electricity_price_per_kwh,
        "carbon_factor_kg_per_kwh": state.grid_carbon_kg_per_kwh,
        "latest_energy_savings_pct": state.energy_savings_pct,
        "avg_indoor_temp_c": state.avg_indoor_temp_c,
    }
    exp_list = [
        {
            "id": e.id,
            "experiment_code": e.experiment_code,
            "name": e.name,
            "status": e.status,
            "summary": (e.results_json or {}).get("summary"),
        }
        for e in experiments
    ]
    model_list = [
        {
            "id": m.id,
            "model": m.model_type,
            "target": m.target,
            "horizon_min": m.horizon_minutes,
            "promoted": bool(getattr(m, "is_promoted", False)),
            "metrics": m.metrics_json,
        }
        for m in models
    ]
    path = generate_full_research_report(summary, exp_list, model_list, fmt=format)
    media = "text/markdown" if format == "md" else "text/html"
    return FileResponse(path, media_type=media, filename=Path(path).name)


@router.get("/reports/file/{name}")
def download_report_file(name: str):
    from fastapi.responses import FileResponse
    safe = Path(name).name
    path = get_settings().ARTIFACTS_DIR / "reports" / safe
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report file not found")
    return FileResponse(path, filename=safe)


# ---------------- What-if scenario builder ----------------
@router.post("/simulation/what-if")
def run_what_if(req: WhatIfRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    building = db.query(Building).filter(Building.code == req.building_code).first()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")
    bcfg = building_to_sim_config(building)
    from app.simulation.local_rc import LocalThermalSimulator
    from app.optimization.controllers import get_controller
    import copy
    settings = get_settings()
    orig_min, orig_max = settings.COMFORT_MIN_C, settings.COMFORT_MAX_C
    settings.COMFORT_MIN_C = min(req.comfort_min_c, req.comfort_max_c)
    settings.COMFORT_MAX_C = max(req.comfort_min_c, req.comfort_max_c)
    try:
        sim = LocalThermalSimulator()
        state = sim.reset(building_config=bcfg, scenario=req.scenario, seed=req.seed, occupancy_multiplier=req.occupancy_multiplier)
        ctrl = get_controller(req.controller_type)
        total_kwh = 0.0
        comfort_violations = 0
        degree_hours = 0.0
        history=[]
        for _ in range(req.steps):
            decisions = ctrl.decide(state, bcfg)
            actions = {c:d.action for c,d in decisions.items()}
            state = sim.step(actions=actions, dt_seconds=900)
            total_kwh += state.total_energy_kwh
            step_viol=0
            for z in state.zones.values():
                if z.occupancy > 0:
                    if z.current_temp_c < settings.COMFORT_MIN_C:
                        step_viol += 1; degree_hours += (settings.COMFORT_MIN_C-z.current_temp_c)*0.25
                    elif z.current_temp_c > settings.COMFORT_MAX_C:
                        step_viol += 1; degree_hours += (z.current_temp_c-settings.COMFORT_MAX_C)*0.25
            comfort_violations += step_viol
            history.append({"step":state.step_index,"sim_time_iso":state.sim_time_iso,"energy_kwh":round(state.total_energy_kwh,4),"indoor_temp_c":state.avg_indoor_temp_c,"outdoor_temp_c":state.outdoor_temp_c,"occupancy":state.total_occupancy,"cost_usd":round(state.total_energy_kwh*req.tariff_per_kwh,4),"carbon_kg":round(state.total_energy_kwh*req.carbon_factor_kg_per_kwh,4)})
    finally:
        settings.COMFORT_MIN_C, settings.COMFORT_MAX_C = orig_min, orig_max

    return {
        "building_code": req.building_code,
        "controller_type": req.controller_type,
        "scenario": req.scenario,
        "steps": req.steps,
        "seed": req.seed,
        "occupancy_multiplier": req.occupancy_multiplier,
        "tariff_per_kwh": req.tariff_per_kwh,
        "carbon_factor_kg_per_kwh": req.carbon_factor_kg_per_kwh,
        "comfort_band_c": [min(req.comfort_min_c,req.comfort_max_c), max(req.comfort_min_c,req.comfort_max_c)],
        "total_energy_kwh": round(total_kwh,4),
        "total_cost_usd": round(total_kwh*req.tariff_per_kwh,4),
        "total_carbon_kg": round(total_kwh*req.carbon_factor_kg_per_kwh,4),
        "comfort_violation_zone_steps": comfort_violations,
        "degree_hours_outside_band": round(degree_hours,4),
        "history": history,
    }


# ---------------- Reports ----------------
@router.get("/reports/summary")
async def generate_report(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    db: Session = Depends(get_db),
):
    state = await orchestrator.get_current_state()
    models = db.query(TrainedModelRecord).order_by(TrainedModelRecord.id.desc()).limit(10).all()
    experiments = db.query(ExperimentRun).order_by(ExperimentRun.id.desc()).limit(10).all()
    agg_rows = (
        db.query(TelemetryRecord)
        .filter(TelemetryRecord.run_id == state.run_id, TelemetryRecord.zone_code.is_(None))
        .order_by(TelemetryRecord.step_index.asc())
        .all()
    )

    if format == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["step", "sim_time", "building", "controller", "data_source", "energy_kwh", "baseline_note", "avg_temp_c", "outdoor_temp_c", "occupancy", "predicted_energy_kwh"])
        for r in agg_rows:
            writer.writerow([
                r.step_index, r.sim_time_iso, state.building_code, state.controller_type,
                r.data_source, r.energy_kwh, state.baseline_energy_kwh,
                r.indoor_temp_c, r.outdoor_temp_c, r.occupancy, r.predicted_energy_kwh,
            ])
        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=smart_e3mar_report_run_{state.run_id}.csv"},
        )

    total_kwh = round(sum(r.energy_kwh for r in agg_rows), 2)
    total_cost = round(total_kwh * state.electricity_price_per_kwh, 4)
    total_carbon = round(total_kwh * state.grid_carbon_kg_per_kwh, 4)
    return {
        "report_title": f"Smart E3mar Operational & Research Report - {state.building_code}",
        "data_source_label": state.data_source_label,
        "run_id": state.run_id,
        "controller_type": state.controller_type,
        "scenario": state.scenario,
        "steps_recorded": len(agg_rows),
        "cumulative_energy_kwh": total_kwh,
        "cumulative_cost_usd": total_cost,
        "cumulative_carbon_kg": total_carbon,
        "tariff_per_kwh": state.electricity_price_per_kwh,
        "carbon_factor_kg_per_kwh": state.grid_carbon_kg_per_kwh,
        "latest_energy_savings_pct": state.energy_savings_pct,
        "avg_indoor_temp_c": state.avg_indoor_temp_c,
        "comfort_violations_latest": state.comfort_violations_count,
        "anomaly_alerts": state.anomaly_alerts,
        "trained_models": [
            {"id": m.id, "model": m.model_type, "target": m.target, "horizon_min": m.horizon_minutes, "metrics": m.metrics_json, "promoted": bool(getattr(m, 'is_promoted', False))}
            for m in models
        ],
        "experiments": [
            {"id": e.id, "code": e.experiment_code, "name": e.name, "summary": (e.results_json or {}).get("summary"), "artifact_json_path": (e.results_json or {}).get("artifact_json_path")}
            for e in experiments
        ],
        "recent_decisions": [d.model_dump() for d in state.latest_decisions[:8]],
    }

# ---------------- WebSocket Live Stream ----------------
@router.websocket("/ws/simulation")
async def simulation_websocket(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        state = await orchestrator.get_current_state()
        await websocket.send_json(state.model_dump())
        while True:
            # Keep socket alive; handle optional client ping messages
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
    except Exception:
        await ws_manager.disconnect(websocket)
