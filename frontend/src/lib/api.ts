import type { BuildingOut, DashboardSummary, SimulationState, TrainedModel } from "@/types/api";

const API_BASE = "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore non-json
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () => request<Record<string, any>>("/health"),
  getBuildings: () => request<BuildingOut[]>("/buildings"),
  generateBuilding: (payload: Record<string, any>) =>
    request<BuildingOut>("/buildings/generate", { method: "POST", body: JSON.stringify(payload) }),
  deleteBuilding: (code: string) =>
    request<Record<string, any>>(`/buildings/${encodeURIComponent(code)}`, { method: "DELETE" }),
  getDashboardSummary: (buildingCode: string, limit = 48) =>
    request<DashboardSummary>(`/dashboard/summary?building_code=${encodeURIComponent(buildingCode)}&limit=${limit}`),
  getZoneHistory: (zoneCode: string, limit = 24) =>
    request<{ zone_code: string; history: Array<Record<string, any>> }>(`/zones/${encodeURIComponent(zoneCode)}/history?limit=${limit}`),

  // Simulation control
  getSimState: () => request<SimulationState>("/simulation/state"),
  startSim: () => request<SimulationState>("/simulation/start", { method: "POST" }),
  pauseSim: () => request<SimulationState>("/simulation/pause", { method: "POST" }),
  resumeSim: () => request<SimulationState>("/simulation/resume", { method: "POST" }),
  resetSim: () => request<SimulationState>("/simulation/reset", { method: "POST" }),
  stepSim: () => request<SimulationState>("/simulation/step", { method: "POST" }),
  configureSim: (payload: Record<string, any>) =>
    request<SimulationState>("/simulation/config", { method: "PATCH", body: JSON.stringify(payload) }),

  // Prediction
  getFeatureDocs: () => request<Record<string, string>>("/prediction/features"),
  listModels: (buildingCode?: string) =>
    request<TrainedModel[]>(`/prediction/models${buildingCode ? `?building_code=${buildingCode}` : ""}`),
  trainModels: (payload: Record<string, any>) =>
    request<Record<string, any>>("/prediction/train", { method: "POST", body: JSON.stringify(payload) }),
  runForecast: (payload: Record<string, any>) =>
    request<Record<string, any>>("/prediction/forecast", { method: "POST", body: JSON.stringify(payload) }),

  // Optimization
  recommendOptimization: (payload: Record<string, any>) =>
    request<Record<string, any>>("/optimization/recommend", { method: "POST", body: JSON.stringify(payload) }),
  trainRL: (timesteps = 4096) =>
    request<Record<string, any>>(`/optimization/train-rl?timesteps=${timesteps}`, { method: "POST" }),

  // Explainability
  getShapExplanation: (modelId?: number, sampleIndex = -1) =>
    request<Record<string, any>>(
      `/explainability/shap?${modelId ? `model_id=${modelId}&` : ""}sample_index=${sampleIndex}`
    ),
  getDecisionExplanations: (limit = 12) =>
    request<Record<string, any>>(`/explainability/decisions?limit=${limit}`),

  // Real datasets
  getBdg2Summary: () => request<Record<string, any>>("/datasets/bdg2/summary"),
  getBdg2Sample: (limit = 200) => request<Record<string, any>>(`/datasets/bdg2/sample?limit=${limit}`),
  getSmartlivingSummary: () => request<Record<string, any>>("/datasets/smartliving/summary"),
  getSmartlivingSample: (limit = 200) => request<Record<string, any>>(`/datasets/smartliving/sample?limit=${limit}`),

  // Experiments
  getExperimentCatalog: () => request<Record<string, { name: string; category: string }>>("/experiments/catalog"),
  listExperiments: () => request<Array<Record<string, any>>>("/experiments"),
  runExperiment: (payload: Record<string, any>) =>
    request<Record<string, any>>("/experiments/run", { method: "POST", body: JSON.stringify(payload) }),
  getExperimentExportUrl: (id: number) => `${API_BASE}/experiments/${id}/export`,
  getExperimentArtifactUrl: (id: number, kind: "json" | "csv" = "json") => `${API_BASE}/experiments/${id}/artifact?kind=${kind}`,
  generateExperimentReport: (id: number) => request<Record<string, any>>(`/experiments/${id}/report`, { method: "POST" }),
  getReportFileUrl: (name: string) => `${API_BASE}/reports/file/${encodeURIComponent(name)}`,

  // What-if
  runWhatIf: (payload: Record<string, any>) => request<Record<string, any>>("/simulation/what-if", { method: "POST", body: JSON.stringify(payload) }),

  // Model registry
  promoteModel: (id: number) => request<Record<string, any>>(`/prediction/models/${id}/promote`, { method: "POST" }),
  rollbackModel: (id: number) => request<Record<string, any>>(`/prediction/models/${id}/rollback`, { method: "POST" }),

  // Reports
  getReportSummary: () => request<Record<string, any>>("/reports/summary?format=json"),
  getReportCsvUrl: () => `${API_BASE}/reports/summary?format=csv`,
  getFullReportUrl: (format: "html" | "md" = "html") => `${API_BASE}/reports/research-report?format=${format}`,
};
