# PHI-FLOW
### Fault-Aware Sparse Reconstruction of Urban Wind Fields with Regional Uncertainty Calibration

<p align="left">
  <img src="https://img.shields.io/badge/Version-v0.5.0--prep-blue" alt="Version">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="License">
  <img src="https://img.shields.io/badge/CFD-Verified%20Solver%20Behaviour%20(Not%20Validated)-orange" alt="CFD status">
  <img src="https://img.shields.io/badge/Organization-PHI%20Lab-111111" alt="PHI Lab">
</p>

**PHI-FLOW** (`v0.5.0-prep`, MIT License) is a simulation-first research framework developed at the **Physics Hybrid Integrity Lab (PHI Lab)**, Nigeria, investigating reliable three-dimensional reconstruction of urban airflow from sparse, noisy, and potentially faulty measurements.

> **Research status (`v0.5.0-prep` — branch `cleanup/v0.5-prep`, not yet tagged/released):**
> - **CFD status:** **Verified solver behaviour — NOT experimentally validated.** Raw wind-tunnel station CSVs (AIJ Case A / Meng & Hibi 1998, CEDVAL) have not yet been ingested; FAC2 / hit-rate metrics are pending.
> - **Convergence status:** Convergence plan documented in [`cfd/cases/aij_isolated_building/CONVERGENCE_PLAN.md`](cfd/cases/aij_isolated_building/CONVERGENCE_PLAN.md). `system/fvSolution`, `system/fvSchemes`, `system/blockMeshDict`, `system/snappyHexMeshDict`, and `system/controlDict` updated for `pimpleFoam`/`simpleFoam` convergence (relaxation 0.3–0.6, `nNonOrthogonalCorrectors 2`, tolerance 1e-07, boundary-layer prism layers, force-coefficient + wake-probe monitoring). **CFD has not yet been re-run on WSL2/Linux/HPC** — OpenFOAM is not installed on this workstation. All saved runs remain `CFD_RANS_UNCONVERGED` (Table 1 below).
> - **Multi-geometry:** OpenFOAM case templates added for `urban_canyon` (2-building street canyon, spacing 2H) and `building_cluster` (4-building interference wakes), each with STL auto-generation from `phi_flow.geometry`. Transient gust case `gust_transient` (pimpleFoam, sinusoidal gust + direction ramp) added.
> - **Grid sensitivity status:** **Grid independence is NOT claimed.** Under uniform `wake_level=1` Celik et al. (2008) GCI, wake length `L_w` converges **oscillatorily** (`asymptotic ratio = 0.269`), and peak reverse velocity `min U_x` has **`GCI_fine = 33.79%`** (`e_a21 = 9.12%`).
> - **Uncertainty status:** Conformal-style scales reported here are **calibrated** and **marginal / region-stratified** — **NOT guaranteed under distribution shift** (exchangeability is violated across correlated voxels and repeated calibration draws) and **NOT certified** for aviation safety or operational UAM control.
> - **Scope note:** Real-city **Abuja CBD** experiments live on a separate experimental branch (`exp/abuja-cbd-v0.5`) and are **excluded** from `main` and the canonical JWEIA manuscript.

---

## 1. Headline Benchmark: 4-Orbit Symmetry-Aware Hold-Out (`CFD_RANS_UNCONVERGED`)

Because the isolated `1:1:2` prism (`10 × 10 × 20 m`) sits in a symmetric square domain `[-100, 100]² × [0, 100] m`, diagonal mirror reflection (`(x,y) → (y,x), (u,v) → (v,u)`) maps `θ ↔ 90° − θ`:

- `0° ↔ 90°`: vector RMSE = `0.0150 m/s` (`0.164%` of `U_ref`)
- `15° ↔ 75°`: vector RMSE = `0.0265 m/s` (`0.288%` of `U_ref`)
- `30° ↔ 60°`: vector RMSE = `0.0130 m/s` (`0.141%` of `U_ref`)

Thus only **4 independent flow orbits** exist: `{0°, 90°}`, `{15°, 75°}`, `{30°, 60°}`, `{45°}`. Holding out an entire orbit prevents mirror-twin leakage into `fit` or `cal` (leaving `2` orbits in `fit`, `1` in `cal`, `1` in `test`; `n_modes = 2`). See [`results/cfd_orbit_holdout/report.md`](results/cfd_orbit_holdout/report.md).

| Method | RMSE (m/s) `[min, max orbit]` | Wake RMSE | PICP@95 | Wake q25 Cov | Shear Cov | Free Cov | MPIW@95 | NLL | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `idw` | 2.028 `[1.863, 2.244]` | 2.916 | 0.865 | 0.715 | 0.924 | 0.898 | 3.102 | 1.780 | 0/7 |
| `rbf` | 3.243 `[2.092, 3.989]` | 3.886 | 0.668 | 0.570 | 0.688 | 0.724 | 2.259 | 3.514 | 0/7 |
| `gp` | 2.061 `[1.911, 2.252]` | 3.075 | 0.973 | 0.905 | 0.994 | 0.999 | 5.030 | 1.275 | 0/7 |
| `gappy_pod` | 2.430 `[1.310, 3.459]` | 2.689 | 0.255 | 0.260 | 0.258 | 0.244 | 0.173 | 694.158 | 0/7 |
| `fa_pod_scalar_fix32` | 2.311 `[1.250, 3.459]` | 2.968 | 0.959 | 0.908 | 0.979 | 0.971 | 7.240 | 1.591 | 6/7 |
| `fa_pod_reg_fix32` | 2.311 `[1.250, 3.459]` | 2.968 | 0.959 | **0.925** | 0.967 | 0.975 | 6.107 | 1.477 | 6/7 |
| `fa_pod_reg_cal` | 2.307 `[1.262, 3.402]` | 2.895 | 0.962 | **0.933** | 0.970 | 0.974 | **5.646** | 1.518 | 2/7 |

With only 2 independent training orbits, POD has **higher RMSE than IDW and GP** (`2.31` vs `2.03–2.06 m/s`), while regional scaling lifts wake coverage (`0.908 → 0.925 → 0.933`) and narrows intervals (`7.24 → 6.11 → 5.65 m/s`).

### Secondary Benchmark: 7-Direction Leave-One-Direction-Out (Mirror-Twin Context)
Retained strictly as a secondary comparison (`results/cfd_lodo_v03/report.md` and `results/cfd_v04_ablation/report.md`), where mirror twins remain inside the training set. Unconfounded `2⁴ = 16` factorial ablation findings:
- **Regional scaling alone (`A`):** `0.0000 m/s` RMSE change, `0.000` FAR/TPR change; lifts wake coverage `+3.91 pp` (`τ_z=3.2`: `0.916 → 0.955`, NLL `0.404 → 0.262`) and `+5.86 pp` (`τ_z=12.38`: `0.840 → 0.899`, NLL `0.622 → 0.512`).
- **Calibrated threshold alone (`B: 3.2 → 12.38`):** drives 100% of the RMSE increase (`1.272 → 1.533 m/s`), 100% of the sensor FAR drop (`10.2% → 1.3%`), and 100% of the fault-TPR drop (`stuck_last_cal60: 93% → 0%`, `misplaced: 65% → 20%`). An exploratory **test-side sensitivity sweep** notes an operating knee at `τ_z ∈ [5, 6]`; runtime gating defaults continue to calibrate `τ_z` strictly from the held-out calibration set.
- **Downgrade count (`C: min_flag 1 → 2`):** cuts fault-free downgrades `76.0% → 49.5%` (`τ_z=3.2`) and `19.0% → 1.0%` (`τ_z=12.38`).
- **Legacy inflation `ABSTAIN` (`D`):** comparing conformal-scaled `adaptive_mult ≥ 2.2` caused **100% false `ABSTAIN`** on fault-free CFD runs; **disabled by default** in `v0.5.0-prep` (`abstain_on_mult=False`).

---

## 2. CFD Final Residual & Convergence Table (Table 1)

| Case | Final `Time` | `Ux_init` | `Uy_init` | `Uz_init` | `p_init` | `k_init` | `eps/omega` | `cont_global` | Tail `bnd` | Strict Status Label |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `quadrant/dir_0` | 550 | 1.70e-05 | 4.04e-04 | 2.48e-04 | **1.54e-03** | 9.07e-05 | 1.79e-05 | 1.29e-09 | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_15` | 450 | 4.69e-04 | 1.46e-03 | 7.67e-03 | **2.98e-02** | 1.97e-03 | 4.31e-04 | 5.29e-09 | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_30` | 450 | 5.78e-04 | 8.49e-04 | 7.99e-03 | **3.00e-02** | 2.13e-03 | 5.55e-04 | 1.60e-08 | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_45` | 450 | 5.31e-04 | 5.17e-04 | 6.12e-03 | **2.43e-02** | 1.62e-03 | 4.57e-04 | −8.11e-08 | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_60` | 450 | 8.42e-04 | 5.73e-04 | 7.93e-03 | **2.98e-02** | 2.11e-03 | 5.50e-04 | 5.07e-08 | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_75` | 450 | 1.43e-03 | 4.61e-04 | 7.48e-03 | **3.01e-02** | 1.97e-03 | 4.32e-04 | 3.73e-08 | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_90` | 450 | 2.94e-04 | 1.26e-05 | 1.79e-04 | **1.35e-03** | 6.08e-05 | 1.19e-05 | 8.24e-10 | 0 | `CFD_RANS_UNCONVERGED` |
| `gci_coarse (wl=0, orig)` | 208 | 2.94e-06 | 8.21e-05 | 4.48e-05 | 9.25e-05 | 2.03e-05 | 1.64e-06 | 1.83e-09 | 0 | `CFD_RANS_UNCONVERGED`* |
| `gci_coarse_wl1 (new)` | 550 | 1.45e-05 | 3.01e-04 | 1.59e-04 | **1.31e-03** | 4.86e-05 | 9.02e-06 | −1.28e-09 | 0 | `CFD_RANS_UNCONVERGED` |
| `gci_medium (wl=1)` | 550 | 1.70e-05 | 4.04e-04 | 2.48e-04 | **1.54e-03** | 9.07e-05 | 1.79e-05 | 1.29e-09 | 0 | `CFD_RANS_UNCONVERGED` |
| `gci_fine (wl=1)` | 550 | 2.96e-05 | 8.12e-04 | 4.77e-04 | **2.27e-03** | 1.60e-04 | 3.87e-05 | 1.52e-09 | 0 | `CFD_RANS_UNCONVERGED` |
| `isolated_v02 (kOmegaSST)` | 306 | 7.50e-07 | 1.45e-05 | 5.61e-05 | 3.87e-05 | 9.15e-05 | 1.08e-06 | 3.21e-10 | **2** | `CFD_RANS_UNCONVERGED` |

*\*`gci_coarse (wl=0)` met `≤ 1e-4` on all initial residuals with `0` trailing bounding messages, but lacks a saved probe-drift history required by the strict dual convergence criterion.*

---

## 3. Grid Sensitivity (Both Tables Kept; Exact Celik et al. 2008, No Assumed `p=2`)

### 3A. Original `v0.4.0` GCI (`coarse` lacked `wake_level=1`; `results/openfoam_multidir/gci_summary/`)
- `gci_coarse` (`13,152` cells, `wl=0`): `L_w = 17.350 m`, `min U_x = −1.4617 m/s`, RMS to medium = `0.9783 m/s`.
- `gci_medium` (`52,744` cells, `wl=1`): `L_w = 27.674 m`, `min U_x = −1.3992 m/s`.
- `gci_fine` (`96,672` cells, `wl=1`): `L_w = 27.595 m`, `min U_x = −1.5396 m/s`, RMS to medium = `0.0734 m/s`.
- Exact Celik `L_w`: `r21=1.224, r32=1.589, e_a21=0.286%, e_a32=37.306%`, **oscillatory**, `p_obs` capped at `10.0`, `asymptotic_range_ratio = 0.898`.

### 3B. Uniform `wake_level=1` GCI (`results/openfoam_multidir/gci_uniform_summary/`)
- `gci_coarse_wl1` (`26,676` cells, `wl=1`): `L_w = 24.699 m`, `min U_x = −1.2788 m/s`, RMS to medium = **`0.2404 m/s`**.
- `medium → fine` centerline RMS = **`0.0734 m/s`**.
- **Wake length `L_w`:** `r21=1.224, r32=1.255, e_a21=0.288%, e_a32=10.749%`, **oscillatory**, `p_obs` capped at `10.0`, **`asymptotic_range_ratio = 0.269 ≠ 1.0`**.
- **Peak reverse velocity `min U_x`:** **monotonic** (`p = 1.439`), `e_a21 = 9.119%`, `e_a32 = 8.605%`, **`GCI_fine = 33.789%`**, `asymptotic_range_ratio = 1.625`.
- **Conclusion:** **Grid independence is NOT claimed.**

---

## 4. Reproducing From a Clean Checkout
```bash
# 1. Automated unit, contract, symmetry, export-time, and default-gating tests (24 tests)
PYTHONPATH=src python -m pytest -W ignore -v

# 2. Headline 4-orbit symmetry-aware hold-out
PYTHONPATH=src:. python experiments/run_orbit_holdout.py

# 3. Exact Celik (2008) GCI analysis (original table)
PYTHONPATH=src python experiments/analyze_gci.py

# 4. Secondary 7-dir LODO & v0.4.0 comparison
PYTHONPATH=src python experiments/run_phase1_phase2_phase3.py
PYTHONPATH=src:. python experiments/run_v04_comparison.py

# 5. Cross-geometry reconstruction benchmarks (isolated / urban canyon / building cluster)
PYTHONPATH=src python experiments/run_cross_geometry_benchmark.py

# 6. Time-varying / gust reconstruction benchmark
PYTHONPATH=src python experiments/run_time_varying_benchmark.py

# 7. Fault detection curves (7 fault types × magnitude × 200 seeds)
PYTHONPATH=src python experiments/run_fault_detection_curves.py

# 8. Validity-flag analysis across regions and fault scenarios
PYTHONPATH=src python experiments/run_validity_flag_analysis.py

# 9. Interactive dashboard (stdlib ThreadingHTTPServer, NOT live CFD)
PYTHONPATH=src python -m phi_flow.api --port 8088
```

### Running CFD cases (requires OpenFOAM on WSL2 / Linux / HPC)
```bash
# AIJ isolated building (steady RANS, convergence plan in CONVERGENCE_PLAN.md)
cd cfd/cases/aij_isolated_building && chmod +x Allrun && ./Allrun

# Urban canyon street canyon (2 buildings, spacing 2H)
cd cfd/cases/urban_canyon && chmod +x Allrun && ./Allrun

# Building cluster interference (4 buildings, varying heights)
cd cfd/cases/building_cluster && chmod +x Allrun && ./Allrun

# Transient gust / direction ramp (pimpleFoam, sinusoidal gust)
cd cfd/cases/gust_transient && chmod +x Allrun && ./Allrun
```

---

## 5. Safety Boundaries & Author / Licence
- **Not claimed:** Certified aviation/UAM software, operational wind warnings, guaranteed uncertainty under shift, live CFD in the dashboard, grid independence, or wind-tunnel validation.
- **Author:** Mohammed Bello Sani, Physics Hybrid Integrity Lab (PHI Lab), Nigeria (`email: TODO`, `ORCID: TODO`).
- **Licence:** MIT License (`LICENSE`). External OpenStreetMap data (on separate experimental branch only) retains © OpenStreetMap contributors (`ODbL 1.0`).
