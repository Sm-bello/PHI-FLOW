# PHI-FLOW v0.4.0 vs v0.3.0 — Regional Conformal UQ & Calibrated Threshold Ablation (`CFD_RANS`)

> Calibrated strictly on held-out calibration direction (`cal != test`, `cal not in fit`). No tuning on test data.
> Coverage is **marginal/region-conditional calibrated**, NOT guaranteed under distribution shift, NOT certified.

## 1. LODO Regional 95% Coverage (7 held-out CFD directions)
| Variant | RMSE | Marginal PICP@95 | Wake q25 | Shear | Freestream | MPIW@95 |
|---|---:|---:|---:|---:|---:|---:|
| `v03_scalar_fixed` | 1.272 | 0.943 | **0.848** | 0.965 | 0.995 | 1.457 |
| `v04_regional_cal` | 1.533 | 0.942 | **0.899** | 0.949 | 0.970 | 1.826 |

## 2. Fault-Free 200-Seed Monte Carlo False Alarms (`dir=45°`)
| Variant | Calibrated `innov_thresh` | Sensor-level FAR | System Downgrade Rate | Wake Cov@95 |
|---|---:|---:|---:|---:|
| `v03_scalar_fixed` | 3.200 | 10.2% | 76.0% | 0.851 |
| `v04_regional_cal` | 12.375 | **1.2%** | **1.0%** | **0.941** |

## 3. Fault Detection Trade-off (TPR, 50 trials/type, `dir=45°`)
| Fault | `v03_scalar_fixed` | `v04_regional_cal` |
|---|---:|---:|
| `stuck_zero` | 100.0% | 89.0% |
| `stuck_last` | 93.0% | 0.0% |
| `spike` | 100.0% | 97.0% |
| `drift` | 100.0% | 90.0% |
| `bias` | 99.0% | 92.0% |
| `misplaced` | 65.0% | 20.0% |
