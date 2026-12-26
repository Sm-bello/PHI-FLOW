# PHI-FLOW v0.3.0 — Preliminary Results Fact Sheet

> Strict format: numbers, setups, limits, and one-line evidence basis per claim. No proposal prose.
> Data-source labels used throughout: `CFD_RANS` (OpenFOAM v2406 `simpleFoam`), `SYNTHETIC_ANALYTICAL_BASELINE` (analytical test fixture only).

## 1. Software & Test Suite
- Repository: `https://github.com/Sm-bello/PHI-FLOW`, version `v0.3.0` (`pyproject.toml` + `src/phi_flow/`). — *Evidence: git tree and `pyproject.toml`.*
- Automated unit & contract tests: `10 passed, 4 warnings` (`pytest -v` in Python 3.13.5, `pytest 8.3.4`), including snapshot-leakage guard (`assert_no_snapshot_leakage`), all 7 fault types, reliability diagram, descriptive `validity_reason`, and `INSIDE SOLID` corridor check. — *Evidence: `tests/test_phi_flow_core.py` run output.*
- Six data contracts (`CoordinateFrame` ENU↔WGS84, `FlowField`, `SensorNetwork`/`SensorObservation`, `ReconstructionResult`, `ValidationReport`, REST API) kept backwards-compatible. — *Evidence: `src/phi_flow/contracts.py` and `docs/architecture-spec-v1.md`.*

## 2. CFD Setup, Convergence & Grid Sensitivity (`CFD_RANS`)
- Solver & model: OpenFOAM v2406 `simpleFoam`, `realizableKE`, `libs ("libatmosphericModels.so")`, two-stage discretization (`bounded Gauss upwind` 100 iters → `bounded Gauss linearUpwind grad(U)` to iter 450). — *Evidence: `cfd/cases/aij_multidir/run_multidir.sh` and `run_quadrant.sh`.*
- Geometry & domain: isolated 1:1:2 prism (`W=10 m, D=10 m, H=20 m`), symmetric square domain `[-100, 100]^2 × [0, 100] m` (`5H` each horizontal side), per-face dynamic inlet/outlet BCs (no blocking symmetry walls for oblique wind angles). — *Evidence: `cfd/cases/aij_multidir/run_multidir.sh` and `log.checkMesh`.*
- Roughness & wall functions: `z0 = 0.05 m`, `d = 0.0 m`, `Uref = 8.0 m/s` at `Zref = 20 m`, `Cs = 1.0`, `Ks = 0.49 m` (satisfies `Ks <= z_p` for first cell center `z_p ~ 0.96–1.92 m`, Blocken et al. 2007). — *Evidence: `run_quadrant.sh` and `log.blockMesh`.*
- `bounding k` / `bounding epsilon` count in final 200 lines of stage 2: **`0`** on all 7 wind directions (`0°, 15°, 30°, 45°, 60°, 75°, 90°`) and all 3 GCI meshes (`13,152`, `52,744`, `96,672` cells). — *Evidence: `results/openfoam_multidir/quadrant/dir_*/log.simpleFoam.stage2`.* (Contrast: v0.2.0 `kOmegaSST` + `Ks=10 m` case had `91` `bounding k` messages up to `807 m²/s²`.)
- Final residuals (`dir_0` / `dir_90`, iter `430` / `350`): `p_init = 1.54e-3 / 1.35e-3`, `k_init = 9.07e-5 / 6.08e-5`, `eps_init = 1.79e-5 / 1.19e-5`. — *Evidence: `log.simpleFoam.stage2`.*
- Final residuals (oblique `dir_15–75°`, capped at `endTime=450`): **NOT yet at `1e-4`** (`p_init = 0.024–0.030`, `k_init = 1.62e-3–2.13e-3`, `eps_init = 4.31e-4–5.55e-4`). — *Evidence: `results/openfoam_multidir/quadrant/dir_*/log.simpleFoam.stage2`.*
- Wall `y+` (medium mesh, `52,744` cells): ground `min 8,360–9,486`, `max 72,489–81,199`, `avg 46,679–47,008`; building `min 11,019–12,738`, `max 53,615–64,808`, `avg 25,863–28,960`. Full-scale outer log-law regime; **not** wall-resolved (`y+ ~ 1`). — *Evidence: `results/openfoam_multidir/quadrant/dir_*/log.yPlus.real`.*
- 4-fold symmetry check: `dir_0` vs `dir_90` ground `y+` avg = `46,683.6` vs `46,679.0` (`0.01%` diff); `dir_15` vs `dir_75` = `46,807.6` vs `46,805.4`; `dir_30` vs `dir_60` = `47,008.4` vs `47,007.1`. — *Evidence: `log.yPlus.real`.*
- 3-mesh grid sensitivity (`dir_0`, `y=0, z=10 m`):
  - Coarse (`13,152` cells, `wake_level=0`): `min U_x = -1.462 m/s`, wake length `L_w = 17.350 m (0.867 H)`.
  - Medium (`52,744` cells, `wake_level=1`): `min U_x = -1.399 m/s`, wake length `L_w = 27.674 m (1.384 H)`.
  - Fine (`96,672` cells, `wake_level=1`): `min U_x = -1.540 m/s`, wake length `L_w = 27.595 m (1.380 H)`.
  - Centerline RMS diff: coarse→medium `0.9783 m/s`, medium→fine **`0.0734 m/s`**.
  - Wake-length relative diff `e_21 = 0.29%`, `e_32 = 37.31%`, Roache `GCI_fine = 0.72%` (`r_21 = 1.224, r_32 = 1.589, p_used = 2.0`, capped from oscillatory/asymptotic ratio — note coarse mesh did not have `wake_level=1`). — *Evidence: `results/openfoam_multidir/gci_summary/gci_metrics.json` and `gci_centerline.png`.*
- Exported 3D regular ENU grid: `(23, 23, 12) = 6,348` points (`6,303` fluid, `45` solid masked), `[-44, 44]^2 × [1, 45] m`, one CSV per direction. — *Evidence: `results/openfoam_multidir/quadrant/dir_*/enu_grid_3d_k_p_U.csv`.*
- **Wind-tunnel validation status:** **NOT YET VALIDATED.** Raw station CSVs from AIJ Case A / Meng & Hibi (1998) or CEDVAL could not be retrieved programmatically in this session; FAC2/hit-rate metrics are pending download of the raw measurement file. Current OpenFOAM status is **verified solver behaviour**, not validated. — *Evidence: absent raw WT CSV in repo.*

## 3. Leave-One-Direction-Out Reconstruction (`CFD_RANS`, 3-way Fit/Cal/Test Split)
- Split per fold (`7` directions): `5` directions POD `fit()`, `1` separate direction `calibrate_conformal()`, `1` held-out test direction; `assert_no_snapshot_leakage` enforced on all pairs. `N=16` `rooftop_perimeter` sensors, `σ=0.25 m/s` white Gaussian noise. — *Evidence: `experiments/run_phase1_phase2_phase3.py` and `results/cfd_lodo_v03/metrics.json`.*
- `idw`: RMSE `1.991 m/s` `[1.914, 2.080]`, wake RMSE `2.868 m/s`, `PICP@95` `0.880 [0.847, 0.904]`, `MPIW@95` `3.147 m/s`, latency p50/p95 `44.82 / 51.61 ms`. — *Evidence: `results/cfd_lodo_v03/report.md`.*
- `rbf`: RMSE `3.207 m/s` `[2.597, 3.759]`, wake RMSE `3.735 m/s`, `PICP@95` `0.665 [0.610, 0.756]`, `MPIW@95` `2.280 m/s`, latency p50/p95 `15.55 / 21.97 ms`. — *Evidence: `results/cfd_lodo_v03/report.md`.*
- `gp`: RMSE `2.031 m/s` `[1.886, 2.168]`, wake RMSE `3.043 m/s`, `PICP@95` `0.977 [0.961, 0.991]`, `MPIW@95` `5.155 m/s`, latency p50/p95 `958.34 / 1451.42 ms`. — *Evidence: `results/cfd_lodo_v03/report.md`.*
- `gappy_pod` (uncalibrated): RMSE `1.289 m/s` `[0.914, 1.814]`, wake RMSE `1.894 m/s`, `PICP@95` **`0.451 [0.284, 0.533]`** (severely overconfident), `MPIW@95` `0.242 m/s`, latency p50/p95 `8.76 / 14.83 ms`. — *Evidence: `results/cfd_lodo_v03/report.md`.*
- `gappy_pod_fault_aware` (split-conformal, no `max(1.0, ...)` floor): RMSE `1.272 m/s` `[0.865, 1.857]`, wake RMSE `2.130 m/s`, `PICP@95` **`0.943 [0.929, 0.960]`**, `MPIW@95` `1.457 m/s`, latency p50/p95 `12.22 / 16.31 ms`. — *Evidence: `results/cfd_lodo_v03/report.md`.*
- Raw split-conformal scales across 7 LODO folds (no floor): `[2.756, 4.179, 2.107, 3.373, 2.408, 2.306, 3.221]`. — *Evidence: `results/cfd_lodo_v03/metrics.json`.*

## 4. Uncertainty Calibration Limits (`CFD_RANS`)
- Split-conformal coverage is **marginal** and **calibrated** on held-out directions; it is **NOT guaranteed** under distribution shift (unseen geometries, unmodeled fault regimes) and is **NOT certified**. — *Evidence: statistical assumption of split conformal prediction.*
- Reliability diagram (LODO, uncalibrated → split-conformal): `50% → 0.403 / 0.741`, `80% → 0.605 / 0.902`, `90% → 0.721 / 0.928`, `95% → 0.782 / 0.943` (conservative at 50–80%, near nominal at 90–95%). — *Evidence: `results/cfd_lodo_v03/reliability_diagram.png`.*
- Per-region 95% coverage (`gappy_pod_fault_aware`, LODO): `freestream_high_q75 = 0.995 [0.986, 1.000]`, `mid_shear_layer = 0.965 [0.948, 0.980]`, **`wake_low_speed_q25 = 0.848 [0.813, 0.890]`** (under-covers inside wake by ~10 percentage points despite marginal `0.943`). — *Evidence: `results/cfd_lodo_v03/report.md`.*

## 5. 200-Seed Monte Carlo & Fault-Detection Curves (`CFD_RANS`, `dir=45°`, `cal=60°`)
- `N=200` seeds, random `N=16` sensor placement, `σ=0.25 m/s`, fault-free:
  - `gappy_pod_fault_aware`: RMSE `0.954 ± 0.193 [p5 0.791, p95 1.257]`, wake RMSE `1.751 m/s`, `PICP@95` `0.976 [0.941, 0.997]`, latency `p50/p95/p99 = 12.75 / 18.99 / 22.54 ms`.
  - `gappy_pod`: RMSE `1.029 ± 0.287 [0.796, 1.593]`, wake RMSE `1.862 m/s`, `PICP@95` `0.691 [0.404, 0.894]`, latency `9.35 / 14.04 / 18.03 ms`.
  - `rbf`: RMSE `1.925 ± 0.393 [1.513, 2.519]`, wake RMSE `2.950 m/s`, `PICP@95` `0.817 [0.722, 0.884]`, latency `16.08 / 20.64 / 22.21 ms`.
  - `idw`: RMSE `2.175 ± 0.189 [1.895, 2.493]`, wake RMSE `3.792 m/s`, `PICP@95` `0.842 [0.750, 0.908]`, latency `39.70 / 46.43 / 48.50 ms`. — *Evidence: `results/cfd_lodo_v03/metrics.json`.*
- **Fault-free false-alarm rate (200 seeds, `gappy_pod_fault_aware`, `innov_thresh=3.2`):** sensor-level **`10.2%`**, system-level unnecessary downgrade (`VALID → DEGRADED`) **`76.0%`**. Reported untuned. — *Evidence: `results/cfd_lodo_v03/report.md`.*
- Fault detection rate (50 trials/pt, 2 faulty sensors / 16): `dropout` `100%`, `stuck_zero` `100%`, `stuck_last` `93%`, `misplaced` **`65%`**, `spike` `23% @ 0.5 → 79% @ 1.0 → 100% @ ≥2.0 m/s`, `drift` `23% @ 0.5 → 75% @ 1.0 → 99% @ 2.0 → 100% @ ≥4.0 m/s`, `bias` `22% @ 0.5 → 76% @ 1.0 → 97% @ 2.0 → 99% @ 4.0 → 100% @ ≥8.0 m/s`. — *Evidence: `results/cfd_lodo_v03/fault_detection_vs_magnitude.png`.*

## 6. Synthetic Pipeline Verification (`SYNTHETIC_ANALYTICAL_BASELINE` — NOT CFD)
- Retained strictly for pipeline regression checking (`results/foundation_benchmark/report.md`), separated from `CFD_RANS` results. Under `N=16`, `rooftop_perimeter`, `u_ref=8.0, dir=0°, gust=+1.5 m/s`, `stuck_spike`: `gappy_pod` RMSE `1.764 m/s, PICP@95=0.329`, `gappy_pod_fault_aware` RMSE `0.207 m/s, PICP@95=0.977`. — *Evidence: `results/foundation_benchmark/report.md`.*
- When calibrated on gust-free `15°` analytical flow with NO `max(1.0, ...)` floor, `raw_conformal_scale = 0.507`, dropping `PICP@95` to `0.871` (single draw) and `0.756` (50-seed random placement) under gusty `0°` shift. — *Evidence: `PhiFlowService` smoke-test output.*

## 7. Known Limits & Open Items
- Only `1` isolated building geometry tested so far (zero cross-geometry generalization test yet).
- Only steady `realizableKE` RANS (`52,744` cells on LODO); no IDDES/LES or rotor/eVTOL wake coupling yet.
- Oblique `dir_15–75°` CFD residuals stopped at `endTime=450` above `1e-4` on `p` (`p_init ~ 0.024–0.030`).
- Raw AIJ/CEDVAL wind-tunnel CSVs not yet ingested (FAC2/hit-rate pending).
- Fault-free system-level downgrade rate (`76.0%`) is too high due to fixed `innov_thresh=3.2` tuned earlier on analytical fields.
- Scalar marginal conformal scaling under-covers the wake (`0.848` vs `0.95`).

## 8. `v0.4.0` Ablation — Region-Conditional Conformal UQ & Calibrated Threshold (`CFD_RANS`)
- Calibration uses a separate held-out wind direction (`cal != test`, `cal not in fit`, `10` noisy draws); no tuning on test data. — *Evidence: `experiments/run_v04_comparison.py`, `results/cfd_v04_ablation/report.md`.*
- LODO 95% coverage (`v0.3.0` scalar → `v0.4.0` regional): marginal `0.943 → 0.942`, **wake q25 `0.848 → 0.899`**, shear `0.965 → 0.949`, freestream `0.995 → 0.970`, MPIW `1.457 → 1.826 m/s`. — *Evidence: `results/cfd_v04_ablation/metrics.json`.*
- Trade-off — LODO RMSE: `1.272 → 1.533 m/s` (worse by `+0.261 m/s`). — *Evidence: `results/cfd_v04_ablation/metrics.json`.*
- Fault-free 200-seed MC (`dir=45°`): `innov_thresh` `3.200 → 12.375` (calibrated from `cal`), sensor-level FAR **`10.2% → 1.2%`**, system downgrade rate **`76.0% → 1.0%`**, wake q25 coverage **`0.851 → 0.941`**. — *Evidence: `results/cfd_v04_ablation/report.md`.*
- Fault-detection trade-off (TPR, 50 trials/type, `dir=45°`, `v0.3.0 → v0.4.0`): `stuck_zero` `100% → 89%`, `spike (4 m/s)` `100% → 97%`, `drift (4 m/s)` `100% → 90%`, `bias (4 m/s)` `99% → 92%`, `misplaced` `65% → 20%`, **`stuck_last` `93% → 0.0%`** (spatial innovation gate cannot catch a sensor stuck at a valid nearby-direction value; temporal zero-variance check is required). — *Evidence: `results/cfd_v04_ablation/v04_ablation.png`.*

## 9. Real-City Geometry Pipeline — Abuja CBD (`OpenStreetMap`, ODbL 1.0)
- Extracted `440 × 440 m` Abuja CBD patch (`9.0550°N, 7.4900°E, 476 m` AGL ENU origin) via `src/phi_flow/osm_urban.py` (pure stdlib Overpass API → `wgs84_to_enu` → ear-clipping extruded watertight ASCII STL). — *Evidence: `geometry/abuja_cbd/buildings_metadata.json`, `abuja_cbd.stl` (`30,106` bytes), `abuja_cbd_preview.png`.*
- Data-completeness audit: **`7` buildings ≥ 25 m²**, height provenance = **`{'imputed_default': 7}`** (`0%` explicit OSM `height` or `building:levels` tags). Not surveyed CAD; motivates supplementing with Google Open Buildings 2.5D / Microsoft ML heights and height-uncertainty sweeps. — *Evidence: `geometry/abuja_cbd/buildings_metadata.json`.*
