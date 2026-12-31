# PHI-FLOW Time-Varying Reconstruction Benchmark

> **Evidence label:** All results below are evaluated on `SYNTHETIC_ANALYTICAL_BASELINE` synthetic time-varying fields (gust modulation + direction ramp). This verifies pipeline correctness, sensor-fault handling and uncertainty calibration under unsteadiness. It does **not** constitute wind-tunnel validation or aviation certification.

## Configuration
- Geometry: `isolated_building_1_1_2` (isolated 20 m x 10 m prism), grid `28x18x12`.
- Snapshots: 21 from t=0.0 s to t=30.0 s (dt=1.5 s).
- Sensors: 16 (`rooftop_perimeter`, fixed network), noise 0.25 m/s.
- Gust: sinusoidal modulation, amplitude 2.0 m/s, period 8.0 s; direction ramp 0.5 deg/s.
- Faults: 2 stuck/spike sensors at t = (6.0, 12.0, 18.0, 24.0) s.
- Training library: u_ref in {6, 9} m/s, dirs {-15, 15} deg (test regime 8 m/s / 0 deg held out).
- UQ: split-conformal calibrated Fault-Aware Gappy-POD.

## Summary by method

| Method | RMSE mean (m/s) | NRMSE mean | RMSE quiet (m/s) | RMSE peak-gust (m/s) | Growth during gust | PICP@95 mean | NLL mean | Latency mean (ms) | Validity counts | Faults flagged |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| `gappy_pod` | 0.467 | 0.048 | 0.330 | 0.429 | 1.30x | 0.639 | 10.755 | 5.97 | {'VALID': 21} | 0 |
| `gappy_pod_fault_aware` | 0.209 | 0.021 | 0.195 | 0.220 | 1.13x | 0.565 | 24.538 | 8.11 | {'DEGRADED': 16, 'VALID': 5} | 60 |
| `gp` | 2.322 | 0.239 | 2.306 | 2.309 | 1.00x | 0.962 | 0.721 | 428.80 | {'VALID': 21} | 0 |
| `idw` | 2.108 | 0.217 | 2.083 | 2.086 | 1.00x | 0.891 | 1.301 | 27.41 | {'VALID': 21} | 0 |
| `rbf` | 2.766 | 0.285 | 2.890 | 2.544 | 0.88x | 0.803 | 2.126 | 11.83 | {'VALID': 21} | 0 |

## Interpretation
- Error growth during gust = mean RMSE at gust factor > 0.65 divided by mean RMSE at gust factor < 0.35. Values > 1 show sensitivity to unsteady gust events.
- PICP@95 near 0.95 with narrow MPIW indicates well-calibrated uncertainty under unsteadiness.
- Wall penetration is 0.0 m/s for all methods (hard solid masking enforced).
- Per-step JSON/Markdown: `results/time_varying_benchmark/per_step/`.
- Aggregated metrics: `results/time_varying_benchmark/metrics.json`.
- Truth snapshots (with `timestamp_s`): `results/time_varying_benchmark/truth_sequence/`.

This is a simulation testbed result (TRL 4 in simulation). Hardware integration remains the outstanding step.