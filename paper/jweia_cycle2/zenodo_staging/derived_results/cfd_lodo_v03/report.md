# PHI-FLOW v0.3.0 — CFD_RANS LODO, 200-seed Monte Carlo & Conformal Calibration Report

> **Data-source label:** `CFD_RANS` — OpenFOAM v2406 `simpleFoam` (`realizableKE`, 52,744 cells, symmetric square domain `[-100,100]^2 x [0,100] m`, `z0=0.05 m`, `Ks=0.49 m <= z_p`, `Cs=1.0`, two-stage upwind→linearUpwind).
> **Uncertainty note:** Split-conformal coverage reported here is **marginal** and **calibrated** on held-out directions — it is **NOT guaranteed** under distribution shift (unseen geometries or unmodeled fault regimes) and is **NOT certified** for aviation safety.

## 1. Leave-One-Direction-Out (LODO) Summary (3-way Fit / Cal / Test Split)

| Method | RMSE (m/s) mean [95% CI] | Wake RMSE (m/s) | PICP@95 mean [p5, p95] | MPIW@95 (m/s) | Latency p50/p95 (ms) |
|---|---:|---:|---:|---:|---:|
| `idw` | 1.991 [1.914, 2.080] | 2.868 | 0.880 [0.847, 0.904] | 3.147 | 44.82 / 51.61 |
| `rbf` | 3.207 [2.597, 3.759] | 3.735 | 0.665 [0.610, 0.756] | 2.280 | 15.55 / 21.97 |
| `gp` | 2.031 [1.886, 2.168] | 3.043 | 0.977 [0.961, 0.991] | 5.155 | 958.34 / 1451.42 |
| `gappy_pod` | 1.289 [0.914, 1.814] | 1.894 | 0.451 [0.284, 0.533] | 0.242 | 8.76 / 14.83 |
| `gappy_pod_fault_aware` | 1.272 [0.865, 1.857] | 2.130 | 0.943 [0.929, 0.960] | 1.457 | 12.22 / 16.31 |

Raw split-conformal scales found across LODO folds (no `max(1.0, ...)` floor): `[2.756, 4.179, 2.107, 3.373, 2.408, 2.306, 3.221]`.

## 2. 200-Seed Monte Carlo (`dir=45°`, `cal=60°`, random `N=16` placement, `σ=0.25 m/s`)

| Method | RMSE mean ± std [p5, p95] | Wake RMSE mean | PICP@95 mean [p5, p95] | Latency p50/p95/p99 (ms) |
|---|---:|---:|---:|---:|
| `idw` | 2.175 ± 0.189 [1.895, 2.493] | 3.792 | 0.842 [0.750, 0.908] | 39.70 / 46.43 / 48.50 |
| `rbf` | 1.925 ± 0.393 [1.513, 2.519] | 2.950 | 0.817 [0.722, 0.884] | 16.08 / 20.64 / 22.21 |
| `gappy_pod` | 1.029 ± 0.287 [0.796, 1.593] | 1.862 | 0.691 [0.404, 0.894] | 9.35 / 14.04 / 18.03 |
| `gappy_pod_fault_aware` | 0.954 ± 0.193 [0.791, 1.257] | 1.751 | 0.976 [0.941, 0.997] | 12.75 / 18.99 / 22.54 |

**Fault-free False-Alarm Rate (200 seeds, `gappy_pod_fault_aware`):** sensor-level `10.2%`, system-level downgrade `76.0%`.

## 3. Reliability Diagram (LODO, Withheld Fluid Points)

| Nominal | Uncalibrated FA-POD | Split-Conformal FA-POD |
|---:|---:|---:|
| 50% | 0.403 | 0.741 |
| 80% | 0.605 | 0.902 |
| 90% | 0.721 | 0.928 |
| 95% | 0.782 | 0.943 |

## 4. Per-Region 95% Coverage (LODO, Split-Conformal FA-POD)

| Region | Mean Coverage | p5 | p95 |
|---|---:|---:|---:|
| `wake_low_speed_q25` | 0.848 | 0.813 | 0.890 |
| `mid_shear_layer` | 0.965 | 0.948 | 0.980 |
| `freestream_high_q75` | 0.995 | 0.986 | 1.000 |

## 5. Fault Detection Rate (50 trials/pt, `dir=45°`, 2 faulty sensors out of 16)

| Fault Type | Mag (m/s) | Detection Rate | False-Alarm Rate | RMSE (m/s) | PICP@95 |
|---|---:|---:|---:|---:|---:|
| `dropout` | 0.0 | 100.0% | 11.1% | 0.932 | 0.980 |
| `stuck_zero` | 0.0 | 100.0% | 13.3% | 0.904 | 0.984 |
| `stuck_last` | 0.5 | 93.0% | 11.6% | 0.897 | 0.981 |
| `stuck_last` | 1.0 | 93.0% | 11.6% | 0.897 | 0.981 |
| `stuck_last` | 2.0 | 93.0% | 11.6% | 0.897 | 0.981 |
| `stuck_last` | 4.0 | 93.0% | 11.6% | 0.897 | 0.981 |
| `stuck_last` | 8.0 | 93.0% | 11.6% | 0.897 | 0.981 |
| `stuck_last` | 12.0 | 93.0% | 11.6% | 0.897 | 0.981 |
| `spike` | 0.5 | 23.0% | 11.6% | 0.927 | 0.979 |
| `spike` | 1.0 | 79.0% | 11.3% | 0.942 | 0.981 |
| `spike` | 2.0 | 100.0% | 11.1% | 0.937 | 0.982 |
| `spike` | 4.0 | 100.0% | 11.3% | 0.933 | 0.982 |
| `spike` | 8.0 | 100.0% | 11.6% | 0.934 | 0.983 |
| `spike` | 12.0 | 100.0% | 11.7% | 0.934 | 0.983 |
| `drift` | 0.5 | 23.0% | 11.4% | 0.941 | 0.978 |
| `drift` | 1.0 | 75.0% | 11.7% | 0.937 | 0.980 |
| `drift` | 2.0 | 99.0% | 11.9% | 0.916 | 0.982 |
| `drift` | 4.0 | 100.0% | 11.6% | 0.918 | 0.983 |
| `drift` | 8.0 | 100.0% | 12.0% | 0.918 | 0.983 |
| `drift` | 12.0 | 100.0% | 12.4% | 0.916 | 0.983 |
| `bias` | 0.5 | 22.0% | 11.1% | 0.936 | 0.979 |
| `bias` | 1.0 | 76.0% | 11.1% | 0.944 | 0.979 |
| `bias` | 2.0 | 97.0% | 11.4% | 0.958 | 0.980 |
| `bias` | 4.0 | 99.0% | 11.7% | 0.966 | 0.979 |
| `bias` | 8.0 | 100.0% | 12.0% | 0.925 | 0.982 |
| `bias` | 12.0 | 100.0% | 12.1% | 0.930 | 0.982 |
| `misplaced` | 0.0 | 65.0% | 11.7% | 0.931 | 0.980 |
