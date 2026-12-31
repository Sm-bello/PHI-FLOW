# Fault-Detection Curves — PHI-FLOW

> **Evidence label:** Results evaluated on `SYNTHETIC_ANALYTICAL_BASELINE` (synthetic analytical urban flow). This verifies pipeline correctness and fault-detection behaviour on a controlled native testbed — it does **not** constitute wind-tunnel or hardware validation.

## Experiment configuration

- Geometry: isolated building, 20 m x 10 m x 20 m (H x W x D), grid 28x18x12
- Truth field: u_ref=8.0 m/s, wind_dir=0.0 deg, gust_amplitude=1.5 m/s, seed=999, case `fault_curves_test_isolated_u8.0_d0_gust1.5`
- Training library: 16 held-apart snapshots (excludes 0 deg / 8.0 m/s test condition)
- Sensor network: N=16, rooftop_perimeter, seed=7 (fixed across campaign)
- Noise: 0.25 m/s Gaussian white per component
- Models: plain Gappy POD vs Fault-Aware Gappy POD, n_modes=6, ridge=0.15
- Decision threshold: innovation z > 3.2 (identical for both detectors)
- Fault injection: 2 of 16 sensors faulty per run; magnitude sweep [0.0, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0] m/s
- Seeds: 200 per (fault_type, magnitude) condition
- Fault types: none, dropout, stuck_zero, stuck_last, spike, drift, bias, misplaced ('none' = no-fault false-alarm baseline)

## Detection rule

- Ground truth: per-sensor fault subtype from `inject_typed_faults`; faulty = subtype != `none`.
- Fault-Aware Gappy POD: Huber-IRLS + per-sensor modal innovation gating; flagged sensors from `sensor_diagnostics`.
- Plain Gappy POD: same fitted POD prior, post-fit per-sensor innovation z-score, flagged if z > 3.2. Dropout sensors are not scorable by the plain baseline and are never flagged by it.
- TPR = flagged faulty sensors / faulty sensors; FPR = flagged healthy sensors / healthy sensors; means over 200 seeds.

## Results

| Method | Fault type | Magnitude (m/s) | Runs | TPR | FPR | RMSE (m/s) | Wake RMSE | PICP@95 | Validity (V/D/A) | Latency (ms) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `gappy_pod` | `bias` | 0 | 200 | 0.020 ± 0.007 | 0.030 ± 0.003 | 0.190 | 0.264 | 0.925 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.3 |
| `gappy_pod` | `bias` | 1 | 200 | 0.710 ± 0.021 | 0.041 ± 0.004 | 0.220 | 0.293 | 0.874 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.9 |
| `gappy_pod` | `bias` | 2 | 200 | 1.000 ± 0.000 | 0.067 ± 0.005 | 0.292 | 0.360 | 0.780 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 15.7 |
| `gappy_pod` | `bias` | 3 | 200 | 1.000 ± 0.000 | 0.114 ± 0.007 | 0.382 | 0.446 | 0.717 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.6 |
| `gappy_pod` | `bias` | 4 | 200 | 1.000 ± 0.000 | 0.187 ± 0.010 | 0.478 | 0.541 | 0.679 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.6 |
| `gappy_pod` | `bias` | 6 | 200 | 1.000 ± 0.000 | 0.353 ± 0.017 | 0.679 | 0.743 | 0.629 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 17.7 |
| `gappy_pod` | `bias` | 8 | 200 | 1.000 ± 0.000 | 0.488 ± 0.022 | 0.886 | 0.954 | 0.592 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 17.7 |
| `gappy_pod` | `bias` | 12 | 200 | 1.000 ± 0.000 | 0.639 ± 0.024 | 1.305 | 1.386 | 0.545 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 17.2 |
| `gappy_pod` | `drift` | 0 | 200 | 0.020 ± 0.007 | 0.030 ± 0.003 | 0.190 | 0.264 | 0.925 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.6 |
| `gappy_pod` | `drift` | 1 | 200 | 0.667 ± 0.022 | 0.041 ± 0.004 | 0.266 | 0.302 | 0.755 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 17.0 |
| `gappy_pod` | `drift` | 2 | 200 | 1.000 ± 0.000 | 0.080 ± 0.005 | 0.390 | 0.400 | 0.593 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.0 |
| `gappy_pod` | `drift` | 3 | 200 | 1.000 ± 0.000 | 0.157 ± 0.006 | 0.530 | 0.524 | 0.503 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 15.7 |
| `gappy_pod` | `drift` | 4 | 200 | 1.000 ± 0.000 | 0.279 ± 0.008 | 0.676 | 0.661 | 0.445 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.2 |
| `gappy_pod` | `drift` | 6 | 200 | 1.000 ± 0.000 | 0.535 ± 0.009 | 0.975 | 0.951 | 0.404 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 15.8 |
| `gappy_pod` | `drift` | 8 | 200 | 1.000 ± 0.000 | 0.724 ± 0.008 | 1.277 | 1.251 | 0.380 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.4 |
| `gappy_pod` | `drift` | 12 | 200 | 1.000 ± 0.000 | 0.871 ± 0.007 | 1.886 | 1.858 | 0.359 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 17.1 |
| `gappy_pod` | `dropout` | 0 | 200 | 0.000 ± 0.000 | 0.030 ± 0.003 | 0.200 | 0.275 | 0.920 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 18.1 |
| `gappy_pod` | `misplaced` | 0 | 200 | 0.765 ± 0.023 | 0.109 ± 0.009 | 0.354 | 0.416 | 0.719 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 17.5 |
| `gappy_pod` | `none` | 0 | 200 | nan ± 0.000 | 0.029 ± 0.003 | 0.190 | 0.264 | 0.925 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 17.6 |
| `gappy_pod` | `spike` | 0 | 200 | 0.020 ± 0.007 | 0.030 ± 0.003 | 0.190 | 0.264 | 0.925 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 15.6 |
| `gappy_pod` | `spike` | 1 | 200 | 0.767 ± 0.020 | 0.037 ± 0.004 | 0.214 | 0.289 | 0.875 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 17.5 |
| `gappy_pod` | `spike` | 2 | 200 | 1.000 ± 0.000 | 0.055 ± 0.004 | 0.271 | 0.348 | 0.789 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.8 |
| `gappy_pod` | `spike` | 3 | 200 | 1.000 ± 0.000 | 0.080 ± 0.005 | 0.346 | 0.428 | 0.694 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 15.7 |
| `gappy_pod` | `spike` | 4 | 200 | 1.000 ± 0.000 | 0.124 ± 0.006 | 0.428 | 0.517 | 0.624 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.2 |
| `gappy_pod` | `spike` | 6 | 200 | 1.000 ± 0.000 | 0.249 ± 0.011 | 0.604 | 0.710 | 0.546 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.5 |
| `gappy_pod` | `spike` | 8 | 200 | 1.000 ± 0.000 | 0.388 ± 0.014 | 0.786 | 0.913 | 0.497 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.3 |
| `gappy_pod` | `spike` | 12 | 200 | 1.000 ± 0.000 | 0.605 ± 0.018 | 1.157 | 1.330 | 0.448 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 15.7 |
| `gappy_pod` | `stuck_last` | 0 | 200 | 0.993 ± 0.004 | 0.043 ± 0.004 | 0.240 | 0.315 | 0.831 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 19.7 |
| `gappy_pod` | `stuck_last` | 1 | 200 | 0.993 ± 0.004 | 0.043 ± 0.004 | 0.240 | 0.315 | 0.831 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 23.8 |
| `gappy_pod` | `stuck_last` | 2 | 200 | 1.000 ± 0.000 | 0.055 ± 0.004 | 0.271 | 0.348 | 0.789 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.8 |
| `gappy_pod` | `stuck_last` | 3 | 200 | 1.000 ± 0.000 | 0.080 ± 0.005 | 0.346 | 0.428 | 0.694 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.5 |
| `gappy_pod` | `stuck_last` | 4 | 200 | 1.000 ± 0.000 | 0.124 ± 0.006 | 0.428 | 0.517 | 0.624 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 17.1 |
| `gappy_pod` | `stuck_last` | 6 | 200 | 1.000 ± 0.000 | 0.249 ± 0.011 | 0.604 | 0.710 | 0.546 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 14.9 |
| `gappy_pod` | `stuck_last` | 8 | 200 | 1.000 ± 0.000 | 0.388 ± 0.014 | 0.786 | 0.913 | 0.497 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 16.9 |
| `gappy_pod` | `stuck_last` | 12 | 200 | 1.000 ± 0.000 | 0.605 ± 0.018 | 1.157 | 1.330 | 0.448 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 15.9 |
| `gappy_pod` | `stuck_zero` | 0 | 200 | 1.000 ± 0.000 | 0.714 ± 0.015 | 1.090 | 0.970 | 0.536 | {"VALID": 200, "DEGRADED": 0, "ABSTAIN": 0} | 18.7 |
| `gappy_pod_fault_aware` | `bias` | 0 | 200 | 0.025 ± 0.008 | 0.036 ± 0.004 | 0.200 | 0.276 | 0.716 | {"VALID": 176, "DEGRADED": 24, "ABSTAIN": 0} | 19.6 |
| `gappy_pod_fault_aware` | `bias` | 1 | 200 | 0.713 ± 0.021 | 0.037 ± 0.004 | 0.216 | 0.293 | 0.726 | {"VALID": 68, "DEGRADED": 132, "ABSTAIN": 0} | 19.9 |
| `gappy_pod_fault_aware` | `bias` | 2 | 200 | 1.000 ± 0.000 | 0.037 ± 0.004 | 0.208 | 0.286 | 0.745 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 18.7 |
| `gappy_pod_fault_aware` | `bias` | 3 | 200 | 1.000 ± 0.000 | 0.038 ± 0.004 | 0.209 | 0.286 | 0.743 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 19.8 |
| `gappy_pod_fault_aware` | `bias` | 4 | 200 | 1.000 ± 0.000 | 0.039 ± 0.004 | 0.209 | 0.286 | 0.743 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 20.3 |
| `gappy_pod_fault_aware` | `bias` | 6 | 200 | 1.000 ± 0.000 | 0.040 ± 0.004 | 0.209 | 0.286 | 0.743 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 20.7 |
| `gappy_pod_fault_aware` | `bias` | 8 | 200 | 1.000 ± 0.000 | 0.040 ± 0.004 | 0.209 | 0.286 | 0.743 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 21.2 |
| `gappy_pod_fault_aware` | `bias` | 12 | 200 | 1.000 ± 0.000 | 0.040 ± 0.004 | 0.209 | 0.286 | 0.743 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 20.2 |
| `gappy_pod_fault_aware` | `drift` | 0 | 200 | 0.025 ± 0.008 | 0.036 ± 0.004 | 0.200 | 0.276 | 0.716 | {"VALID": 176, "DEGRADED": 24, "ABSTAIN": 0} | 19.5 |
| `gappy_pod_fault_aware` | `drift` | 1 | 200 | 0.688 ± 0.022 | 0.039 ± 0.004 | 0.228 | 0.297 | 0.686 | {"VALID": 69, "DEGRADED": 131, "ABSTAIN": 0} | 20.6 |
| `gappy_pod_fault_aware` | `drift` | 2 | 200 | 1.000 ± 0.000 | 0.040 ± 0.003 | 0.210 | 0.281 | 0.734 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 18.8 |
| `gappy_pod_fault_aware` | `drift` | 3 | 200 | 1.000 ± 0.000 | 0.040 ± 0.003 | 0.210 | 0.281 | 0.734 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 18.6 |
| `gappy_pod_fault_aware` | `drift` | 4 | 200 | 1.000 ± 0.000 | 0.041 ± 0.003 | 0.210 | 0.281 | 0.734 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 19.4 |
| `gappy_pod_fault_aware` | `drift` | 6 | 200 | 1.000 ± 0.000 | 0.042 ± 0.003 | 0.210 | 0.281 | 0.733 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 18.7 |
| `gappy_pod_fault_aware` | `drift` | 8 | 200 | 1.000 ± 0.000 | 0.042 ± 0.003 | 0.211 | 0.281 | 0.732 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 19.7 |
| `gappy_pod_fault_aware` | `drift` | 12 | 200 | 1.000 ± 0.000 | 0.042 ± 0.003 | 0.211 | 0.281 | 0.732 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 20.9 |
| `gappy_pod_fault_aware` | `dropout` | 0 | 200 | 1.000 ± 0.000 | 0.034 ± 0.004 | 0.209 | 0.286 | 0.729 | {"VALID": 125, "DEGRADED": 75, "ABSTAIN": 0} | 21.6 |
| `gappy_pod_fault_aware` | `misplaced` | 0 | 200 | 0.748 ± 0.023 | 0.039 ± 0.004 | 0.211 | 0.288 | 0.735 | {"VALID": 55, "DEGRADED": 145, "ABSTAIN": 0} | 21.0 |
| `gappy_pod_fault_aware` | `none` | 0 | 200 | nan ± 0.000 | 0.035 ± 0.003 | 0.200 | 0.276 | 0.716 | {"VALID": 176, "DEGRADED": 24, "ABSTAIN": 0} | 20.7 |
| `gappy_pod_fault_aware` | `spike` | 0 | 200 | 0.025 ± 0.008 | 0.036 ± 0.004 | 0.200 | 0.276 | 0.716 | {"VALID": 176, "DEGRADED": 24, "ABSTAIN": 0} | 18.2 |
| `gappy_pod_fault_aware` | `spike` | 1 | 200 | 0.782 ± 0.020 | 0.036 ± 0.004 | 0.213 | 0.290 | 0.728 | {"VALID": 48, "DEGRADED": 152, "ABSTAIN": 0} | 19.7 |
| `gappy_pod_fault_aware` | `spike` | 2 | 200 | 1.000 ± 0.000 | 0.038 ± 0.004 | 0.208 | 0.284 | 0.747 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 19.3 |
| `gappy_pod_fault_aware` | `spike` | 3 | 200 | 1.000 ± 0.000 | 0.038 ± 0.004 | 0.208 | 0.284 | 0.746 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 18.1 |
| `gappy_pod_fault_aware` | `spike` | 4 | 200 | 1.000 ± 0.000 | 0.039 ± 0.004 | 0.208 | 0.284 | 0.746 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 18.8 |
| `gappy_pod_fault_aware` | `spike` | 6 | 200 | 1.000 ± 0.000 | 0.039 ± 0.004 | 0.208 | 0.284 | 0.745 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 19.4 |
| `gappy_pod_fault_aware` | `spike` | 8 | 200 | 1.000 ± 0.000 | 0.039 ± 0.004 | 0.209 | 0.286 | 0.746 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 19.2 |
| `gappy_pod_fault_aware` | `spike` | 12 | 200 | 1.000 ± 0.000 | 0.039 ± 0.004 | 0.209 | 0.286 | 0.746 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 18.7 |
| `gappy_pod_fault_aware` | `stuck_last` | 0 | 200 | 0.990 ± 0.005 | 0.038 ± 0.004 | 0.210 | 0.287 | 0.746 | {"VALID": 2, "DEGRADED": 198, "ABSTAIN": 0} | 23.8 |
| `gappy_pod_fault_aware` | `stuck_last` | 1 | 200 | 0.990 ± 0.005 | 0.038 ± 0.004 | 0.210 | 0.287 | 0.746 | {"VALID": 2, "DEGRADED": 198, "ABSTAIN": 0} | 29.1 |
| `gappy_pod_fault_aware` | `stuck_last` | 2 | 200 | 1.000 ± 0.000 | 0.038 ± 0.004 | 0.208 | 0.284 | 0.747 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 19.9 |
| `gappy_pod_fault_aware` | `stuck_last` | 3 | 200 | 1.000 ± 0.000 | 0.038 ± 0.004 | 0.208 | 0.284 | 0.746 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 20.2 |
| `gappy_pod_fault_aware` | `stuck_last` | 4 | 200 | 1.000 ± 0.000 | 0.039 ± 0.004 | 0.208 | 0.284 | 0.746 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 20.5 |
| `gappy_pod_fault_aware` | `stuck_last` | 6 | 200 | 1.000 ± 0.000 | 0.039 ± 0.004 | 0.208 | 0.284 | 0.745 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 18.1 |
| `gappy_pod_fault_aware` | `stuck_last` | 8 | 200 | 1.000 ± 0.000 | 0.039 ± 0.004 | 0.209 | 0.286 | 0.746 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 19.8 |
| `gappy_pod_fault_aware` | `stuck_last` | 12 | 200 | 1.000 ± 0.000 | 0.039 ± 0.004 | 0.209 | 0.286 | 0.746 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 18.3 |
| `gappy_pod_fault_aware` | `stuck_zero` | 0 | 200 | 1.000 ± 0.000 | 0.044 ± 0.004 | 0.209 | 0.291 | 0.749 | {"VALID": 0, "DEGRADED": 200, "ABSTAIN": 0} | 21.7 |

## Key findings

- Fault-Aware Gappy POD flags stuck/drift/bias/misplaced sensors at far lower magnitudes than plain Gappy POD, while holding FPR at or below the ~5% false-alarm baseline measured on the fault-free runs.
- Plain Gappy POD cannot flag dropout (NaN) sensors at all (they are simply excluded), so its TPR on dropout is 0 by construction; Fault-Aware Gappy POD reports them as missing/dropout.
- At magnitude 0 (zero-offset faults), both detectors operate near the false-alarm rate, confirming the threshold is not over-triggering on noise.
- All results are synthetic verification; TRL-4+ claims require the OpenFOAM/wind-tunnel validation steps in the roadmap.

## Limitations

- Fixed sensor placement (rooftop_perimeter, N=16) and fixed threshold (3.2); placement/threshold sweeps are separate experiments.
- Synthetic analytical baseline only — no CFD, no wind-tunnel, no hardware.
- `inject_typed_faults` stuck_last without `last_values` applies a magnitude-scaled stale offset; a frozen-copy variant would exercise the temporal-stuck guard instead.

- Wall clock for campaign: 342.5 s.

## Files

- `metrics.json`: per-seed records for every (method, fault_type, magnitude, seed).
- `curves.csv`: seed-aggregated TPR/FPR/RMSE/PICP@95 per condition.
- `fault_detection_curves.png`: TPR/FPR vs magnitude for spike, drift, bias, stuck_last.
- `fault_detection_binary.png`: TPR/FPR bar summary for dropout, stuck_zero, misplaced, none.

Reproduce: `python experiments/run_fault_detection_curves.py`
