# Smart E3mar — Applied AI Research Report & Defense Guide

**Title:** *Smart E3mar (سمارت إعمار): An Explainable, Transferable AI Framework for Predictive Smart-Building Energy Optimization*  
**Last updated:** 24 December 2026  
**Status:** Real-data forecasting, cross-building transfer, conformal uncertainty, cross-dimension XAI, PatchTST deep-sequence evaluation, Local RC closed-loop control, and live Dockerized BOPTEST validation are **all implemented, executed, and archived** in `backend/smart_e3mar.db` and `backend/artifacts/`.

---

## 1. Alignment With Project Research Methodology (8 Steps)

| Step | Requirement | Status in Smart E3mar |
|---|---|---|
| 1. Research Problem | Clearly define the problem beyond building an app | Can transferable, explainable, uncertainty-aware forecasts support comfort-aware HVAC control across varied and unseen buildings? |
| 2. Literature Review | Last 3–5 years + foundational studies | Dou & Zhang (2025), Spencer et al. (2025), Luo et al. (2025), Teixeira et al. (2025), Neubauer et al. (2025), Klanatsky et al. (2025), Nie et al. (PatchTST, 2023), Miller et al. (BDG2, 2020), Blum et al. (BOPTEST, 2021), Nweye et al. (CityLearn, 2023). |
| 3. Research Gap | Joint evaluation gap | Prior work validates forecasting, transfer, XAI, and MPC separately. Smart E3mar evaluates their **combined protocol** on real metered data (forecasting/transfer/uncertainty/XAI) and physics simulators (closed-loop counterfactual control). |
| 4. Proposed Methodology | Clear framework & contribution | Separates **Predictive AI** (`seasonal_naive`, `Ridge`, `XGBoost`, `PatchTST`), **Transfer** (`scratch`, `zero_shot`, `few_shot`), **Uncertainty** (conformal prediction intervals + confidence gating), **XAI** (`SHAP` rank stability + PatchTST `Input×Gradient` + control rationales), and **Prescriptive Control** (`RBC`, `MPC`, `PPO`). |
| 5. Implementation & Experiments | Baselines vs proposed | 16 reproducible experiments (`EXP-1`–`EXP-16`) with chronological splits, site-grouped holdouts, fixed seeds, DB history, and JSON/CSV/HTML artifacts. |
| 6. Evaluation | Scientific metrics & honest trade-offs | `MAE`, `RMSE`, `MAPE≥1kWh`, `R²`, conformal coverage (`PICP`) & interval score, `Spearman`/`Kendall τ`/`Jaccard@5` rank stability, `kWh`, `peak kW`, `USD`, `kg CO₂`, comfort violation hours, degree-hours discomfort, latency, setpoint slew stability. |
| 7. Application / Prototype | Usability demo built on pipeline outputs | FastAPI + SQLite + WebSocket backend (`:8000`) and React/TypeScript/Three.js dashboard (`:5173`) with 9 views including 3D Digital Twin (6 visualization modes, floor isolation, EN/AR RTL) and `1h`/`6h`/`24h` experiment controls. |
| 8. Contribution Level | Applied & empirical integration | Reproducible multi-layer evaluation benchmark uniting real-building energy/sensor datasets with validated BOPTEST closed-loop control under explicit provenance labels. |

---

## 2. Datasets & Simulators (All Local, Free, Open-License)

| Source | Role | Scale / Scope | License / Access |
|---|---|---|---|
| **BDG2** (`backend/data/BDG2`) | Primary real-building electricity forecasting, transfer, uncertainty, XAI | 43 office meters across 11 sites (**746,429** hourly rows, 2016–2017) | CC BY 4.0, Zenodo `3887306` (`doi:10.5281/zenodo.3887306`) |
| **SmartLivingEPC** (`backend/data/SmartLivingEPC`) | Real indoor-sensor temperature forecasting (humidity, CO₂, energy, temp) | 6 real buildings (**26,199** hourly rows, 2025) | CC BY 4.0, Zenodo `15781077` (`doi:10.5281/zenodo.15781077`) |
| **BOPTEST** (`project1_boptest`, Docker `:5000`) | High-fidelity Modelica/FMU closed-loop HVAC validation | 12 official testcases (evaluated on `bestest_air`, January winter heating) | Open-source IBPSA Project 1 |
| **Local RC Simulator** (`local_rc.py`) | Rapid multi-zone 1R1C control, stress, and sensor-noise experiments | Nexus Commercial Tower (24 zones) & Meridian Annex (18 zones, unseen) | Built-in transparent demo physics |

> **Slide update note:** Presentation Slide 8 labels the middle dataset *"SMART COMPANY · EXTRA (one facility)"*. The actual repository uses **SmartLivingEPC** (6 real buildings, public Zenodo dataset, 2025). Update Slide 8 to reflect SmartLivingEPC accurately.

---

## 3. Verified Experimental Results (Executed 24 Dec 2026)

### 3.1 O1 — Real-Building Forecasting (`EXP-9` & `EXP-11`, full 3-model runs)

| Experiment | Dataset & Target | Horizon | Best Model | RMSE | MAE | R² | DB Run |
|---|---|---:|---|---:|---:|---:|---:|
| `EXP-9` | BDG2 Electricity (43 meters, 111,975 test hrs) | **1h** | `xgboost` | **19.3959 kWh** | 6.4565 | **0.9886** | #21 |
| `EXP-9` | BDG2 Electricity (43 meters, 111,835 test hrs) | **24h** | `xgboost` | **39.8128 kWh** | 13.3353 | **0.9519** | #22 |
| `EXP-11` | SmartLivingEPC Indoor Temp (6 bldgs, 3,931 hrs) | **1h** | `ridge` | **0.2826 °C** | 0.1720 | **0.9849** | #26 |
| `EXP-11` | SmartLivingEPC Indoor Temp (6 bldgs, 3,911 hrs) | **24h** | `ridge` | **1.2843 °C** | 1.0021 | **0.6858** | #27 |

### 3.2 O1 — Deep Sequence Benchmark & Neural Attribution (`EXP-12`, BDG2)
*2,000 train windows, 500 val windows, 500 matched test windows, 96h lookback, 24h patches, 8 epochs.*

| Horizon | `seasonal_naive` RMSE (R²) | `ridge` RMSE (R²) | **`patchtst` RMSE (R²)** | `xgboost` RMSE (R²) | DB Run |
|---:|---:|---:|---:|---:|---:|
| **1h** | 80.7848 (0.8090) | 15.8306 (0.9927) | **35.4376 (0.9632)** | **12.7135 (0.9953)** | #32 |
| **24h** | 81.7466 (0.8020) | 68.9963 (0.8589) | **59.0524 (0.8967)** | **53.3417 (0.9157)** | #33 |

- **Key research insight:** At `h=1h`, strong lag autocorrelation favors `xgboost`/`ridge`; at **`h=24h`**, `PatchTST` **outperforms both `ridge` (`59.05` vs `69.00` RMSE, `17.07%` vs `35.65%` MAPE) and `seasonal_naive` (`81.75`)**, approaching `xgboost` (`53.34`).
- **Neural attribution (`Input×Gradient`):**
  - `h=1h` top 5: `energy_kwh`, `energy_lag_1h`, `energy_lag_168h`, `energy_roll_mean_168h`, `dow_cos` (**4/5 overlap with XGBoost SHAP!**).
  - `h=24h` top 5: `dow_sin`, `energy_kwh`, `dow_cos`, `energy_lag_24h`, `energy_lag_168h` (automatically shifting weight to daily/weekly periodicity).

### 3.3 O2 — Transfer to Unseen Buildings (`EXP-10`, 35 source → 8 held-out buildings in `Robin`, `Shrew`)

| Horizon | `scratch` (7d target only) Best RMSE | **`zero_shot` Transfer Best RMSE (R²)** | `few_shot` (+7d target) Best RMSE | Error Reduction vs `scratch` | DB Run |
|---:|---:|---:|---:|---:|---:|
| **1h** | 4.6779 (`ridge`) | **3.9775** (`xgboost`, R²=0.9870) | **3.9445** (`xgboost`) | **−15.7%** | #24 |
| **24h** | 18.2248 (`ridge`) | **8.1795** (`xgboost`, R²=0.9450) | 8.2809 (`xgboost`) | **−55.1%** | #25 |

- **Key research insight:** Zero-shot cross-building transfer delivers **55.1% lower 24h RMSE** than training from scratch on 7 days of target-building data. Adding 7 days of target data (`few_shot`) gave only a tiny gain at `1h` (`+0.0330` RMSE) and slightly hurt at `24h` (`−0.1014` RMSE)—showing that naive pooling can dilute a large multi-building prior when target history is very short.

### 3.4 O3 — Conformal Uncertainty (`EXP-13`, target coverage = `0.95`)

| Horizon | Best Model | Empirical Coverage (`PICP`) | Interval Score (vs `seasonal_naive`) | DB Run |
|---:|---|---:|---:|---:|
| **1h** | `xgboost` | **0.9516** | **118.0026** *(vs 449.45 naive)* | #28 |
| **24h** | `xgboost` | **0.9465** | **264.6550** | #29 |

### 3.5 O3 — SHAP Rank Stability Across Seeds, Time & Sites (`EXP-14`, DB Run #30)

| Stability Dimension | Mean Spearman Rank Corr | Kendall τ | Top-5 Jaccard |
|---|---:|---:|---:|
| Across **3 random seeds** (41, 42, 43) | **0.9435** | **0.8357** | **0.7778** |
| Across **time** (`early_val` vs `late_val`) | **0.9913** | — | — |
| Across **building sites** (pairwise) | **0.9581** | — | — |

### 3.6 O4 — Closed-Loop HVAC Control (`EXP-2`, `EXP-15`, `EXP-16`)

**A. Local RC Multi-Zone Building (`EXP-2`, `nexus_hq`, 24h = 96 steps, seed 42, DB Run #19):**

| Controller | Energy (kWh) | Cost (USD) | Carbon (kg CO₂) | Peak (kW) | Violation Hrs | Discomfort (deg-h) | Slew Std | Savings |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `rule_based` | 885.27 | \$177.81 | 371.81 | 64.18 | 92.0 | 112.17 | 0.8481 | 0.0% |
| **`mpc` (fixed)** | **820.48** | **\$165.42** | **344.60** | **64.03** | **15.5** | **1.76** | **0.1899** | **−7.32%** |
| `rl_ppo` | 1052.07 | \$201.39 | 441.87 | 68.00 | 137.25 | 129.72 | 0.1609 | +18.84% |

*(Fixing plant-model solar/plant/inter-zone terms and removing the blind `eco_vent` override reduced MPC discomfort from `188.54 deg-h` over 4h down to `1.76 deg-h` over 24h—a **98.4% reduction vs RBC** while also cutting energy by **7.32%**.)*

**B. High-Fidelity BOPTEST (`EXP-16`, `bestest_air`, 12h = 48 steps, January heating season, DB Run #31):**

| Controller | Energy (kWh) | Peak (kW) | Violation Hrs (1 zone) | Discomfort (deg-h) | Slew Std |
|---|---:|---:|---:|---:|---:|
| `rule_based` (`18.0°C` setback → `22.0°C`) | **9.147** | 2.384 | 7.25 | 17.553 | 0.5772 |
| **`mpc`** (`19.5°C` setback → `20.7°C` lower bound) | 10.016 (+9.5%) | **1.732 (−27.3%)** | **7.00** | **7.015 (−60.0%)** | **0.2392 (−58.6%)** |
| `rl_ppo` (uncalibrated policy prior) | 17.856 (+95.2%) | 2.180 | 0.25 | 0.085 | 0.2629 |

- **Honest scientific finding:** On `bestest_air`, `rule_based` only used slightly less total energy because its aggressive `18.0°C` overnight setback caused **2.5× more discomfort (`17.55` vs `7.02 deg-h`)**. `mpc` shaved **peak power by 27.3%** and lowered discomfort by **60.0%** with smoother setpoints. Uncalibrated `rl_ppo` fails to transfer zero-shot to winter heating—confirming that RL policies require target-climate retraining or safety layers.

**C. Confidence-Aware Gating (`EXP-15`, 96 steps, noisy/dropped sensors, DB Run #20):**
- Under injected noise (`σ=1.5°C`) and `10%` sensor dropouts, confidence gating reduced energy slightly (`852.52 → 848.35 kWh`) while shifting comfort violations (`51.0 → 55.0 h`).

---

## 4. Direct Answers to the 5 Defense Questions

1. **What is the exact research problem you are trying to solve?**  
   Buildings waste HVAC energy under reactive, fixed-setpoint operation, and data-driven models often fail when moved to new buildings with limited history. We investigate whether **transferable, uncertainty-calibrated, and explainable forecasts** can support **comfort-constrained HVAC control** across varied and unseen buildings.
2. **What is the difference between your proposed idea and existing research?**  
   Prior studies validate forecasting, cross-building transfer, XAI, and MPC in isolation. Smart E3mar unifies them under **one reproducible evaluation protocol** separating real-meter forecasting (`BDG2`, `SmartLivingEPC`) from counterfactual physics control (`BOPTEST`, `Local RC`), measuring **multi-dimensional** trade-offs (error, transfer gap vs scratch, interval calibration, attribution stability across seeds/time/sites, energy, peak kW, and comfort degree-hours).
3. **What is the expected (and now measured) research contribution?**  
   - **Transfer gain:** `zero_shot` beats 7-day `scratch` training by **55.1% RMSE at 24h** (`8.18` vs `18.22`).
   - **Horizon insight:** `PatchTST` beats `Ridge` and `seasonal_naive` at **24h** (`59.05` vs `69.00`/`81.75` RMSE) while `XGBoost` remains strongest on tabular BDG2 (`53.34`).
   - **Trust & calibration:** Conformal 95% intervals hit **`0.9465–0.9516`** empirical coverage; SHAP rankings stay highly stable across **seeds (`0.9435`)**, **time (`0.9913`)**, and **sites (`0.9581`)**, and agree with PatchTST `Input×Gradient` on 4/5 top drivers at `1h`.
   - **Control realism:** Fixed `MPC` saves **7.32% energy** and cuts discomfort **98.4%** in the 24h RC building, and cuts **peak demand by 27.3%** and discomfort **60.0%** in winter BOPTEST `bestest_air`.
4. **Do you have access to a suitable dataset?**  
   Yes — **BDG2** (43 real office meters, 746k hrs, CC BY 4.0) for energy & transfer, **SmartLivingEPC** (6 real 2025 buildings, 26k hrs, CC BY 4.0) for indoor temperature/CO₂/humidity, and **BOPTEST** (Modelica/FMU physics via Docker) for counterfactual closed-loop HVAC evaluation.
5. **How will you prove your proposed approach is better than existing methods?**  
   By comparing against matched baselines under frozen chronological splits and identical comfort bands: `seasonal_naive` & `Ridge` for forecasting (`EXP-9`, `EXP-11`, `EXP-12`), target-only `scratch` training for transfer (`EXP-10`), `seasonal_naive` intervals for conformal uncertainty (`EXP-13`), and `rule_based` control for closed-loop HVAC (`EXP-2`, `EXP-16`).

---

## 5. Honest Limitations & Optional Next Data/Work

- **No real physical building actuation:** Because historical meters lack counterfactuals, closed-loop control is validated in `BOPTEST` and `Local RC`—not a live occupied commercial building. *(Optional future data: a partner BMS/facility testbed with API write access.)*
- **Single-zone BOPTEST testcases:** `bestest_air` and `bestest_hydronic_heat_pump` are single-zone models. For multi-zone commercial validation, extend `BOPTESTAdapter` to `multizone_office_simple_air` (already provisioned in your Docker stack!).
- **PPO training climate:** `RLController` needs training across winter/heating and radiant-slab environments before competing with MPC in January BOPTEST tests.
- **Scale of PatchTST training:** Current CPU runs used `2,000` train / `500` test windows; training on GPU with `20k+` windows could push `PatchTST` closer to or past `XGBoost` at `h=24h`.
