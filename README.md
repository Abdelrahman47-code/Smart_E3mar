<div align="center">

<img src="frontend/public/bg.png" alt="Smart E3mar Banner" width="760" />

# Smart E3mar · سمارت إعمار

**An Explainable, Transferable AI Framework for Predictive Smart-Building Energy Optimization**

*A reproducible applied-AI research platform & interactive 3D Digital Twin uniting real-building forecasting, cross-building transfer learning, calibrated uncertainty, explainable AI (XAI), and comfort-constrained HVAC control.*

</div>

---

## Table of Contents

1. [What Is Smart E3mar?](#what-is-smart-e3mar)
2. [How the Platform Works](#how-the-platform-works)
3. [Who Can Benefit](#who-can-benefit)
4. [Datasets & Simulators (100% Local & Open)](#datasets--simulators-100-local--open)
5. [Verified Research Results](#verified-research-results)
6. [Application Walkthrough (Screenshots)](#application-walkthrough-screenshots)
7. [System Architecture & Module Guide](#system-architecture--module-guide)
8. [Experiment Catalog (EXP-1 to EXP-16)](#experiment-catalog-exp-1-to-exp-16)
9. [Local Setup & Running](#local-setup--running)
10. [Honest Limitations & Future Work](#honest-limitations--future-work)

---

## What Is Smart E3mar?

Buildings consume a major share of global electricity, and **HVAC systems** are the largest flexible load. Conventional building controls rely on **fixed schedules and reactive setpoints**, wasting energy on empty rooms or reacting only after temperatures drift outside comfort bounds. Meanwhile, many AI models trained on one building fail when transferred to another building with limited historical data.

**Smart E3mar** investigates a focused applied-AI research question:

> *Can transferable, uncertainty-calibrated, and explainable forecasts support HVAC decisions that reduce energy use while maintaining thermal comfort across varied and unseen buildings?*

Unlike a single black-box demo, the platform cleanly separates **three AI pillars**:

| AI Pillar | Question Answered | Implemented Methods |
|---|---|---|
| **Predictive AI** | *What is likely to happen?* | Multi-horizon (`15m`, `1h`, `6h`, `24h`) forecasting with `seasonal_naive`, `Ridge`, `Random Forest`, `XGBoost`, PyTorch `LSTM`, and `PatchTST` under strict chronological splits and zero future leakage. |
| **Prescriptive AI** | *What should the system do?* | Closed-loop HVAC control comparing Rule-Based Control (`RBC`), Receding-Horizon Model Predictive Control (`MPC`), Stable-Baselines3 `PPO` Reinforcement Learning, and Manual Override under a shared ASHRAE comfort band (`20.5–24.5°C`). |
| **Explainable AI (XAI)** | *Why did the system decide this?* | Separates statistical **SHAP attributions** (+ cross-seed/time/site rank stability & PatchTST `Input×Gradient` neural attribution) from **causal/trade-off control rationales** for every HVAC action. |

---

## How the Platform Works

1. **Data & Simulation Layer**
   - **Real metered data** (`BDG2`, `SmartLivingEPC`) drives forecasting, cross-building transfer, conformal uncertainty, and explanation stability benchmarks (`EXP-9`–`EXP-14`).
   - **Physics simulators** (`Local RC` for fast multi-zone experiments and Dockerized `BOPTEST` Modelica/FMU emulators for validated physics) evaluate counterfactual closed-loop HVAC control (`EXP-2`–`EXP-8`, `EXP-15`, `EXP-16`).
2. **Backend API & Live Engine (`backend/app/`)**
   - FastAPI serves versioned REST endpoints (`/api/v1/*`) and a free local WebSocket stream (`/ws/simulation`).
   - Runs a parallel **shadow RBC baseline** next to the active AI controller for live, apples-to-apples savings verification.
   - Persists buildings, zones, trained models, telemetry, control decisions, and experiment runs in SQLite (dev) or PostgreSQL (prod).
   - Exports reproducible **CSV, JSON, Markdown (`.md`), and HTML (print-to-PDF)** reports into `backend/artifacts/`.
3. **Interactive Frontend (`frontend/src/`)**
   - React 18 + TypeScript + Vite + Tailwind CSS + Recharts + Three.js / React Three Fiber dashboard with **English / Arabic (RTL)** and **Light / Dark** themes.
   - Includes a **Parametric 3D Building Generator** (`1–10` floors, `2–12` rooms/floor, custom area, height, insulation `U-value`, climate zone, and occupancy density).

---

## Who Can Benefit

- **Researchers & Students:** Reproducible benchmark (`EXP-1`–`EXP-16`) with frozen splits, seeded runs, citations, multi-seed significance tests, and exportable artifacts.
- **Facility & Energy Managers:** Live room-level comfort monitoring, waste/anomaly detection, peak demand tracking, and transparent explanations before changing setpoints.
- **PropTech / ESCO Teams:** Test how well energy models generalize **zero-shot** to new buildings before investing in expensive site instrumentation.
- **Sustainability & Operations Planners:** Track `kWh`, `USD` tariff impact, and configurable `kg CO₂/kWh` carbon footprint across what-if scenarios.

---

## Datasets & Simulators (100% Local & Open)

All code, databases, ML libraries, WebSockets, datasets, and Dockerized BOPTEST run **100% locally with zero paid APIs or cloud dependencies**.

| Source | Role | Scale & Scope | License / Citation |
|---|---|---|---|
| **BDG2** (`backend/data/BDG2/`) | Real electricity forecasting, transfer, uncertainty, XAI | **43** office meters, **11** sites, **746,429** hourly rows (2016–2017) | CC BY 4.0 · [Zenodo 3887306](https://doi.org/10.5281/zenodo.3887306) · [Paper](https://doi.org/10.1038/s41597-020-00712-x) |
| **SmartLivingEPC** (`backend/data/SmartLivingEPC/`) | Real indoor-sensor temperature forecasting | **6** real buildings, **26,199** hourly rows (2025: temp, RH, CO₂, energy) | CC BY 4.0 · [Zenodo 15781077](https://doi.org/10.5281/zenodo.15781077) |
| **BOPTEST** (`project1_boptest/`, Docker `:5000`) | High-fidelity closed-loop HVAC validation | IBPSA Project 1 Modelica/FMU emulators (**12** testcases; evaluated on `bestest_air`) | Open-source · [ibpsa.github.io/project1-boptest](https://ibpsa.github.io/project1-boptest/) |
| **Local RC Simulator** (`local_rc.py`) | Rapid multi-zone experiments & stress tests | 1R1C per-zone thermal network + inter-zone coupling, solar, occupancy, COP-scaled HVAC | Built-in transparent demo physics |

> **Download & setup guide:** Raw datasets are excluded from Git. See [backend/data/README.md](backend/data/README.md) for download links and exact folder placement to reproduce `EXP-9`–`EXP-14`.

---

## Verified Research Results

Full methodology, artifact paths, and defense Q&A are documented in [SMART_E3MAR_RESEARCH_REPORT.md](SMART_E3MAR_RESEARCH_REPORT.md).

### Real-Data Forecasting, Transfer, Uncertainty & XAI

| Experiment | Scope | Horizon | Key Measured Result |
|---|---|---:|---|
| **`EXP-9`** Forecast | BDG2 electricity (43 meters, ~112k test hrs) | `1h` / `24h` | `xgboost`: **19.40 kWh** (`R²=0.9886`) / **39.81 kWh** (`R²=0.9519`) |
| **`EXP-11`** Indoor Temp | SmartLivingEPC (6 buildings, ~3.9k test hrs) | `1h` / `24h` | `ridge`: **0.28°C** (`R²=0.9849`) / **1.28°C** (`R²=0.6858`) |
| **`EXP-12`** Deep Sequence | BDG2 `PatchTST` (2k train / 500 matched test windows) | `1h` / `24h` | At `24h`: **`PatchTST` (`59.05`, `R²=0.8967`) beats `Ridge` (`69.00`) & naive (`81.75`)**; `xgboost` best (`53.34`). At `1h`: `PatchTST` `35.44` (`R²=0.9632`). |
| **`EXP-10`** Transfer | 35 source → 8 unseen buildings (`Robin`, `Shrew`) | `1h` / `24h` | At `24h`: **zero-shot `xgboost` (`8.18`, `R²=0.9450`) cuts RMSE 55.1% vs 7d target-only `scratch` (`18.22`)**. At `1h`: `few_shot` `3.94` vs `zero_shot` `3.98` vs `scratch` `4.68`. |
| **`EXP-13`** Uncertainty | Conformal 95% residual intervals (`xgboost`) | `1h` / `24h` | Coverage **`0.9516`** (score `118.00` vs `449.45` naive) / **`0.9465`** (`264.66`) |
| **`EXP-14`** XAI Stability | `SHAP` rank correlation + `PatchTST` `Input×Gradient` | `1h` | Spearman: **0.9435** (seeds), **0.9913** (time), **0.9581** (sites); **4/5** top-driver overlap with neural attribution |

### Closed-Loop HVAC Control

| Experiment | Environment | Controller | Energy (kWh) | Peak (kW) | Discomfort (deg-h) | Slew Std |
|---|---|---|---:|---:|---:|---:|
| **`EXP-2`** | Local RC (`nexus_hq`, 24h) | `rule_based` | 885.27 | 64.18 | 112.17 | 0.8481 |
| **`EXP-2`** | Local RC (`nexus_hq`, 24h) | **`mpc`** | **820.48 (−7.32%)** | **64.03** | **1.76 (−98.4%)** | **0.1899** |
| **`EXP-2`** | Local RC (`nexus_hq`, 24h) | `rl_ppo` | 1,052.07 (+18.84%) | 68.00 | 129.72 | 0.1609 |
| **`EXP-16`** | BOPTEST (`bestest_air`, Jan, 12h) | `rule_based` (`18°C` setback) | **9.147** | 2.384 | 17.553 | 0.5772 |
| **`EXP-16`** | BOPTEST (`bestest_air`, Jan, 12h) | **`mpc`** (`19.5°C` setback) | 10.016 (+9.5%) | **1.732 (−27.3%)** | **7.015 (−60.0%)** | **0.2392** |
| **`EXP-16`** | BOPTEST (`bestest_air`, Jan, 12h) | `rl_ppo` *(uncalibrated)* | 17.856 (+95.2%) | 2.180 | 0.085 | 0.2629 |

---

## Application Walkthrough (Screenshots)

All screenshots below are captured directly from the running Smart E3mar platform in [`app_screens/`](app_screens/).

### 1. Home Page & Platform Overview

The landing page introduces the research mission, live backend status, verified headline metrics, real datasets, and quick navigation into every module (plus full English/Arabic RTL support and Dark/Light themes).

| Home Hero Banner | Mission, Actions & Live Status |
| :---: | :---: |
| ![Home Hero Banner](app_screens/Screen_1.jpg) | ![Home Actions & Status](app_screens/Screen_2.jpg) |

| AI Pillars & Verified Data Backends |
| :---: |
| ![AI Pillars & Datasets](app_screens/Screen_3.jpg) |

---

### 2. Live Energy Overview & What-If Scenario Builder

Displays real-time WebSocket telemetry (`kWh`, cost, carbon, forecast, savings vs parallel RBC baseline, comfort violations), an interactive **What-If Scenario Builder**, time-series trends, floor/zone breakdowns, and hourly demand patterns.

| Live KPI Cards & 3 AI Pillars | Live Cost/Carbon & What-If Scenario Builder |
| :---: | :---: |
| ![Overview KPIs](app_screens/Screen_4.jpg) | ![What-If Scenario Builder](app_screens/Screen_5.jpg) |

| Historical Trends, Floor Breakdown & Hourly Demand Pattern |
| :---: |
| ![Overview Charts](app_screens/Screen_6.jpg) |

---

### 3. Interactive 3D Digital Twin

Data-driven Three.js building twin supporting **6 live visualization modes** (`Normal 3D`, `Temperature Heatmap`, `Energy Heatmap`, `Occupancy`, `HVAC Status`, `Predicted Temp`), **dynamic floor isolation** (`1–10` floors), animated rooftop HVAC fans, layer toggles (`Sensors`, `Labels`, `Windows/Doors`, `Rooftop HVAC`), a **Room Inspector**, and direct **Create / Layout Building** access.

| Isometric Temperature Heatmap & Room Inspector | Top-Down Floor View & Rooftop HVAC |
| :---: | :---: |
| ![3D Digital Twin Isometric](app_screens/Screen_7.jpg) | ![3D Digital Twin Top-Down](app_screens/Screen_8.jpg) |

---

### 4. Predictive AI — Energy & Thermal Forecasting

Train and evaluate candidate models (`Ridge`, `Random Forest` with 95% CI, `XGBoost`, `PyTorch LSTM`) across `15m`, `1h`, `6h`, and `24h` horizons, manage the **Model Registry** (Inspect / Promote / Rollback), and audit every causal input feature.

| Model Training & Evaluated Models Registry | Causal Input Feature Schema & Provenance |
| :---: | :---: |
| ![Energy Prediction Training](app_screens/Screen_9.jpg) | ![Causal Feature Schema](app_screens/Screen_10.jpg) |

---

### 5. Prescriptive AI — HVAC Control Optimization

Compare `Rule-Based`, `MPC`, and `PPO` recommendations per zone, activate any controller in the live simulation loop, train a Stable-Baselines3 PPO agent, apply manual overrides, and verify savings live against a parallel RBC shadow run.

![AI Optimization](app_screens/Screen_11.jpg)

---

### 6. Building Monitoring — Live Zone Telemetry Matrix

Inspect every zone's current and predicted temperature, humidity, occupancy, HVAC mode, setpoint, energy consumption, comfort band status, and waste/anomaly flags with floor and waste-only filters.

![Building Monitoring](app_screens/Screen_12.jpg)

---

### 7. Explainable AI (XAI)

Strictly separates **statistical feature attribution** (global mean `|SHAP|`, summary distribution, and local sample explanation for prediction models) from **prescriptive causal & trade-off rationales** explaining every HVAC control decision.

| Prediction Feature Attribution (SHAP) | Prescriptive Control Decision Rationales |
| :---: | :---: |
| ![Explainable AI SHAP](app_screens/Screen_13.jpg) | ![Control Decision Rationales](app_screens/Screen_14.jpg) |

---

### 8. Scientific Experiments & Evaluation (`EXP-1`–`EXP-16`)

Configure and execute reproducible single- or multi-seed benchmarks (with mean ± std, 95% CI, and paired statistical tests), choose `1h`/`6h`/`24h` horizons for real-data benchmarks, visualize comparisons, and export CSV/JSON/HTML artifacts.

| Experiment Runner & Configuration | Results Table & Comparison Chart |
| :---: | :---: |
| ![Experiments Configuration](app_screens/Screen_15.jpg) | ![Experiments Results Chart](app_screens/Screen_16.jpg) |

---

### 9. Operational & Research Reports

Download consolidated reports in **CSV**, **Markdown (`.md`)**, **Full HTML (print-to-PDF ready)**, **JSON**, or **Browser Print / PDF**, plus generate standalone single-experiment HTML reports with metrics and SHAP summaries.

| Export Actions, One-Click HTML Report & KPIs | Recent Experiments & Model Registry Snapshot |
| :---: | :---: |
| ![Reports Overview](app_screens/Screen_17.jpg) | ![Reports History](app_screens/Screen_18.jpg) |

---

### 10. Settings & Parametric 3D Building Generator

Switch Dark/Light theme and English/Arabic (RTL) interface, toggle between **Local RC Demo** and **BOPTEST Adapter**, adjust occupancy scaling and random seed, and generate custom multi-floor buildings (`1–10` floors, `2–12` rooms/floor) with automatic 3D geometry, sensors, and RC thermal parameters.

| Theme, Language, Simulator & Runtime Settings | Parametric 3D Building Generator |
| :---: | :---: |
| ![Settings Panel](app_screens/Screen_19.jpg) | ![Parametric Building Generator](app_screens/Screen_20.jpg) |

---

## System Architecture & Module Guide

```text
e:\Smart_E3mar\
├── app_screens/                   # 20 annotated screenshots used in this README
├── backend/
│   ├── app/
│   │   ├── api/routes.py          # FastAPI REST (/api/v1) & WebSocket (/ws/simulation)
│   │   ├── core/                  # Pydantic Settings (.env) & structured logging
│   │   ├── database/ & models/    # SQLAlchemy 2.0 ORM (SQLite dev / PostgreSQL prod)
│   │   ├── simulation/
│   │   │   ├── base.py            # BaseBuildingSimulator interface
│   │   │   ├── local_rc.py        # 1R1C per-zone thermal simulator + 7 scenarios
│   │   │   ├── boptest.py         # IBPSA Project 1 BOPTEST REST adapter
│   │   │   └── building_configs.py# Presets + parametric generator (1-10F, 2-12R)
│   │   ├── prediction/
│   │   │   ├── pipeline.py        # Synthetic sim pipeline (Ridge, RF, XGBoost, LSTM)
│   │   │   ├── bdg2.py            # Real BDG2 loader, EXP-9 & EXP-10 transfer
│   │   │   ├── smartliving.py     # Real SmartLivingEPC loader & EXP-11
│   │   │   ├── patchtst.py        # PatchTST Transformer + Input×Gradient attribution
│   │   │   └── uncertainty.py     # Conformal 95% prediction intervals (EXP-13)
│   │   ├── optimization/
│   │   │   ├── controllers.py     # RBC, MPC, SB3 PPO RL, and Manual controllers
│   │   │   └── confidence.py      # Uncertainty-aware setpoint gating (EXP-15)
│   │   ├── explainability/
│   │   │   ├── explainer.py       # Tree/Linear SHAP global + local attributions
│   │   │   └── stability.py       # Cross-seed, cross-time & cross-site SHAP stability
│   │   ├── experiments/
│   │   │   ├── runner.py          # Unified EXP-1 to EXP-16 runner
│   │   │   └── boptest_eval.py    # Live BOPTEST closed-loop benchmark (EXP-16)
│   │   └── services/              # Orchestrator, seeding, analytics, artifacts, reporting
│   ├── data/                      # Local BDG2 & SmartLivingEPC datasets (CC BY 4.0)
│   ├── artifacts/                 # Persisted models, JSON/CSV metrics & HTML/MD reports
│   └── tests/                     # 17 automated pytest checks
├── frontend/
│   ├── public/                    # logo.png, bg.png, favicon.png
│   └── src/
│       ├── components/twin/       # BuildingTwin3D.tsx (React Three Fiber)
│       ├── pages/                 # Home, Overview, 3D Twin, Prediction, Optimization,
│       │                          # Monitoring, Explainability, Experiments, Reports, Settings
│       ├── i18n/translations.ts   # English (LTR) & Arabic (RTL) dictionary
│       └── lib/api.ts             # Typed REST API client
├── project1_boptest/              # Dockerized IBPSA Project 1 BOPTEST service (:5000)
├── SMART_E3MAR_RESEARCH_REPORT.md # Full research methodology, tables & defense Q&A
└── .gitignore                     # Excludes large datasets, .venv, node_modules & BOPTEST repo
```

---

## Experiment Catalog (`EXP-1` to `EXP-16`)

| Code | Name | Data / Simulator |
|---|---|---|
| `EXP-1` | Energy Prediction Model Benchmark | Local RC (`15m`/`60m`, 4 models) |
| `EXP-2` | Energy Consumption Reduction (`RBC` vs `MPC` vs `RL`) | Local RC |
| `EXP-3` | Thermal Comfort Preservation & Violation Analysis | Local RC |
| `EXP-4` | Generalization to Unseen Building (`Meridian Annex`) | Local RC |
| `EXP-5` | Weather Regime Stress Test (incl. `+8.5°C` shock) | Local RC |
| `EXP-6` | Occupancy Variability Sensitivity (`35%` / `100%` / `145%`) | Local RC |
| `EXP-7` | Noisy & Missing Sensor Robustness | Local RC |
| `EXP-8` | Computational Latency & Control Stability | Local RC |
| `EXP-9` | BDG2 Real-Building Hourly Forecast Benchmark (`1h` / `24h`) | **BDG2** |
| `EXP-10` | BDG2 `Scratch` vs `Zero-Shot` vs `Few-Shot` Transfer (`1h` / `24h`) | **BDG2** |
| `EXP-11` | SmartLivingEPC Indoor Temperature Benchmark (`1h` / `24h`) | **SmartLivingEPC** |
| `EXP-12` | BDG2 `PatchTST` Deep-Sequence Benchmark + Neural Attribution | **BDG2** |
| `EXP-13` | BDG2 Conformal Quantile Forecast Coverage (`95%` target) | **BDG2** |
| `EXP-14` | BDG2 `SHAP` Rank Stability (Seeds, Time & Sites) | **BDG2** |
| `EXP-15` | Confidence-Aware MPC Decision Gating | Local RC |
| `EXP-16` | BOPTEST Closed-Loop Control Validation | **BOPTEST (Docker)** |

---

## Local Setup & Running

### 1. Backend (FastAPI)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
*(Note: the first cold import of PyTorch/XGBoost/SHAP can take ~1 minute before port `8000` accepts connections.)*

### 2. Frontend (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api` and `/ws` directly to `http://127.0.0.1:8000` (WebSocket is completely local and free).

### 3. Optional Datasets (`EXP-9`–`EXP-14`) & BOPTEST Simulator (`EXP-16`)
- **Real datasets:** Follow [backend/data/README.md](backend/data/README.md) to download [BDG2](https://doi.org/10.5281/zenodo.3887306) and [SmartLivingEPC](https://doi.org/10.5281/zenodo.15781077) into `backend/data/`.
- **BOPTEST (Docker Desktop):**
```powershell
powershell -File backend\scripts\start_boptest.ps1 -SkipExperiment
```
- The 4 long-running containers (`web-1` on `5000:8000`, `worker-1`, `minio-1`, `redis-1`) stay green/running.
- The 2 one-time init containers (`provision-1`, `mc-1`) naturally exit once setup completes — **this is normal**.
- Switch from **Local RC Demo** to **BOPTEST Adapter** inside the **Settings** page.

### 4. Automated Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### 5. Production Frontend Build
```powershell
cd frontend
npm run build
```

---

## Honest Limitations & Future Work

- **No live physical BMS actuation:** Historical meter datasets lack counterfactual HVAC actions, so closed-loop control is validated in `BOPTEST` and `Local RC` rather than an occupied commercial building.
- **Single-zone BOPTEST testcase:** `EXP-16` currently evaluates `bestest_air`; extending `BOPTESTAdapter` to `multizone_office_simple_air` (already provisioned in Docker) is natural future work.
- **Uncalibrated winter PPO:** The current `rl_ppo` policy underperforms `MPC` and `RBC` in January heating conditions and needs climate-matched retraining or safety layers.
- **Forecast-to-control coupling & GPU scale:** `EXP-9`–`EXP-14` and `EXP-16` share a unified protocol but run on separate datasets; training `PatchTST` on GPU (`20k+` windows) and integrating uploaded real CSV meter data for custom parametric buildings are key next steps.
- **No user authentication yet:** Intentionally open for frictionless academic evaluation; multi-tenant JWT/RBAC (`Admin`, `Facility Manager`, `Researcher`) is recommended for future cloud deployment.
