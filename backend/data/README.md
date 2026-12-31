# Local Datasets (`backend/data/`)

Large raw datasets are **excluded from Git** (via root `.gitignore`). Download both open-licensed (CC BY 4.0) datasets and place them in the folders below to reproduce `EXP-9` through `EXP-14`.

## 1. Building Data Genome Project 2 (BDG2)

- **Source:** [Zenodo 3887306](https://doi.org/10.5281/zenodo.3887306)
- **Paper:** Miller et al. (2020), *Scientific Data* ([doi.org/10.1038/s41597-020-00712-x](https://doi.org/10.1038/s41597-020-00712-x))
- **License:** CC BY 4.0
- **Expected path:** `backend/data/BDG2/`
  - `data/metadata/metadata.csv`
  - `data/meters/cleaned/electricity_cleaned.csv`
  - `data/weather/weather.csv`
- **Used by:** `EXP-9` (forecasting), `EXP-10` (transfer), `EXP-12` (PatchTST), `EXP-13` (conformal uncertainty), `EXP-14` (SHAP stability).

## 2. SmartLivingEPC (2025 Indoor Sensor Dataset)

- **Source:** [Zenodo 15781077](https://doi.org/10.5281/zenodo.15781077)
- **License:** CC BY 4.0
- **Expected path:** `backend/data/SmartLivingEPC/`
  - Building subfolders (`City hall/`, `Mixed-use building/`, `Private flat/`, `School/`, `Single Family House/`, `Sports Center/`, etc.) containing `*_ENERGYMETER.csv`, `*_TEMPERATURESENSOR.csv`, `*_HUMIDITYSENSOR.csv`, and `*_CO2SENSOR.csv`.
- **Used by:** `EXP-11` (indoor temperature forecasting).

## 3. BOPTEST (Closed-Loop Control Simulator)

BOPTEST is **not** a static dataset — it runs as a separate local Docker stack in `project1_boptest/` on port `5000`. Launch it with:

```powershell
powershell -File backend\scripts\start_boptest.ps1 -SkipExperiment
```
