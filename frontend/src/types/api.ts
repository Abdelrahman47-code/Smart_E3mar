export type NavPage =
  | "home"
  | "overview"
  | "twin"
  | "prediction"
  | "optimization"
  | "monitoring"
  | "explainability"
  | "experiments"
  | "reports"
  | "settings";

export type VisualizationMode =
  | "normal"
  | "temperature"
  | "energy"
  | "occupancy"
  | "hvac"
  | "predicted_temp";

export interface WindowSpec {
  wall: "north" | "south" | "east" | "west";
  offset: number;
  width: number;
  height: number;
}

export interface DoorSpec {
  wall: "north" | "south" | "east" | "west";
  offset: number;
  width: number;
}

export interface SensorSpec {
  id: string;
  kind: "temp_humidity" | "occupancy" | "power_meter";
  position: [number, number, number];
}

export interface ZoneGeometry {
  x: number;
  y: number;
  z: number;
  width: number;
  height: number;
  depth: number;
  windows: WindowSpec[];
  doors: DoorSpec[];
  sensors: SensorSpec[];
  adjacent_zones: string[];
}

export interface ZoneSummary {
  code: string;
  name: string;
  floor: number;
  zone_type: string;
  area_m2: number;
  max_occupancy: number;
  geometry: ZoneGeometry;
}

export interface BuildingOut {
  id: number;
  code: string;
  name: string;
  description: string;
  floors: number;
  total_area_m2: number;
  climate_zone: string;
  is_unseen_test: boolean;
  config_json: Record<string, any>;
  zones: ZoneSummary[];
}

export interface ZoneLiveState {
  zone_code: string;
  name: string;
  floor: number;
  zone_type: string;
  current_temp_c: number;
  predicted_temp_c: number | null;
  humidity_pct: number;
  occupancy: number;
  max_occupancy: number;
  energy_kwh: number;
  hvac_power_kw: number;
  hvac_mode: string;
  setpoint_c: number;
  comfort_status: "cool" | "comfortable" | "warning" | "critical";
  ai_recommendation: string | null;
  waste_detected: boolean;
}

export interface ControlDecision {
  zone_code: string;
  controller_type: string;
  recommended_setpoint_c: number;
  hvac_mode: string;
  expected_energy_kwh: number;
  expected_savings_pct: number | null;
  expected_comfort_impact: string;
  explanation: Record<string, any>;
}

export interface AnomalyAlert {
  type: string;
  severity: "low" | "medium" | "high" | string;
  zone?: string | null;
  message: string;
}

export interface SimulationState {
  run_id: number;
  building_code: string;
  simulator_type: string;
  data_source_label: string;
  status: "running" | "paused" | "stopped";
  speed: number;
  scenario: string;
  controller_type: string;
  step_index: number;
  sim_time_iso: string;
  outdoor_temp_c: number;
  outdoor_humidity_pct: number;
  solar_irradiance_w_m2: number;
  electricity_price_per_kwh: number;
  grid_carbon_kg_per_kwh?: number;
  total_energy_kwh: number;
  total_cost_usd?: number;
  total_carbon_kg?: number;
  predicted_next_energy_kwh: number | null;
  baseline_energy_kwh: number;
  energy_savings_pct: number | null;
  avg_indoor_temp_c: number;
  total_occupancy: number;
  hvac_operational_status: string;
  comfort_violations_count: number;
  waste_alerts: string[];
  anomaly_alerts?: AnomalyAlert[];
  zones: ZoneLiveState[];
  latest_decisions: ControlDecision[];
}

export interface DashboardSummary {
  building_code: string;
  building_name: string;
  data_source_label: string;
  current_energy_kwh: number;
  predicted_energy_kwh: number | null;
  baseline_energy_kwh: number;
  energy_savings_pct: number | null;
  avg_indoor_temp_c: number;
  total_occupancy: number;
  max_occupancy: number;
  hvac_status: string;
  optimization_mode: string;
  history: Array<{
    step: number;
    time: string;
    sim_time_iso: string;
    actual_energy_kwh: number;
    predicted_energy_kwh: number | null;
    indoor_temp_c: number;
    outdoor_temp_c: number;
    occupancy: number;
  }>;
  by_floor: Array<{ floor: string; energy_kwh: number; avg_temp_c: number; occupancy: number }>;
  by_zone: Array<{ zone_code: string; name: string; floor: number; energy_kwh: number; temp_c: number; occupancy: number }>;
  daily_pattern: Array<{ hour: string; avg_energy_kwh: number }>;
}

export interface TrainedModel {
  id: number;
  building_code: string;
  target: string;
  horizon_minutes: number;
  model_type: string;
  dataset_source: string;
  seed: number;
  train_samples: number;
  val_samples: number;
  test_samples: number;
  metrics: { mae: number; rmse: number; mape: number; r2: number };
  feature_names: string[];
  artifact_path: string;
  created_at: string | null;
}
