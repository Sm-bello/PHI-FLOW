# PHI-FLOW Foundation Benchmark Report

> **Evidence label:** Results evaluated on `SYNTHETIC_ANALYTICAL_BASELINE` (unless marked otherwise). This verifies pipeline correctness, sensor-fault handling, and uncertainty calibration — it does **not** constitute wind-tunnel validation or aviation certification.

| Method | Placement | Fault Scenario | Sensors (used/tot) | RMSE (m/s) | NRMSE | Wake RMSE | Div Res | PICP@95 | NLL | Latency (ms) | Validity |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `idw` | `rooftop_perimeter` | `noisy` | 8/8 | 2.317 | 0.238 | 2.709 | 0.162 | 0.901 | 1.405 | 19.81 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `noisy` | 8/8 | 3.158 | 0.325 | 2.606 | 1.219 | 0.547 | 4.860 | 13.11 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `noisy` | 8/8 | 2.444 | 0.251 | 2.866 | 0.086 | 0.963 | 0.819 | 538.61 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 8/8 | 0.267 | 0.027 | 0.319 | 0.359 | 0.956 | -0.890 | 8.24 | `DEGRADED` |
| `gappy_pod_robust` | `rooftop_perimeter` | `noisy` | 8/8 | 0.267 | 0.027 | 0.319 | 0.359 | 0.956 | -0.890 | 10.22 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 8/8 | 0.267 | 0.027 | 0.319 | 0.359 | 0.974 | -0.935 | 10.84 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `noisy` | 16/16 | 2.026 | 0.208 | 3.076 | 0.191 | 0.896 | 1.290 | 36.10 | `VALID` |
| `rbf` | `rooftop_perimeter` | `noisy` | 16/16 | 2.197 | 0.226 | 2.402 | 0.406 | 0.832 | 1.753 | 14.49 | `VALID` |
| `gp` | `rooftop_perimeter` | `noisy` | 16/16 | 2.258 | 0.232 | 3.474 | 0.082 | 0.958 | 0.619 | 513.68 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 16/16 | 0.138 | 0.014 | 0.223 | 0.346 | 0.966 | -1.558 | 8.08 | `VALID` |
| `gappy_pod_robust` | `rooftop_perimeter` | `noisy` | 16/16 | 0.138 | 0.014 | 0.223 | 0.346 | 0.966 | -1.558 | 10.04 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 16/16 | 0.138 | 0.014 | 0.223 | 0.346 | 0.976 | -1.502 | 13.31 | `VALID` |
| `idw` | `rooftop_perimeter` | `noisy` | 32/32 | 1.955 | 0.201 | 3.445 | 0.196 | 0.867 | 1.475 | 63.35 | `VALID` |
| `rbf` | `rooftop_perimeter` | `noisy` | 32/32 | 1.216 | 0.125 | 1.903 | 0.492 | 0.871 | 0.993 | 22.62 | `VALID` |
| `gp` | `rooftop_perimeter` | `noisy` | 32/32 | 1.167 | 0.120 | 2.193 | 0.108 | 0.950 | 0.358 | 621.74 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 32/32 | 0.155 | 0.016 | 0.223 | 0.353 | 0.947 | -1.376 | 7.68 | `VALID` |
| `gappy_pod_robust` | `rooftop_perimeter` | `noisy` | 32/32 | 0.155 | 0.016 | 0.223 | 0.353 | 0.947 | -1.376 | 8.69 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 32/32 | 0.155 | 0.016 | 0.223 | 0.353 | 0.951 | -1.388 | 9.56 | `VALID` |
| `idw` | `random` | `noisy` | 16/16 | 2.052 | 0.211 | 3.725 | 0.219 | 0.935 | 0.529 | 39.84 | `VALID` |
| `gappy_pod` | `random` | `noisy` | 16/16 | 0.220 | 0.023 | 0.346 | 0.371 | 0.976 | -1.403 | 9.03 | `VALID` |
| `idw` | `qr_pivoting` | `noisy` | 16/16 | 2.382 | 0.245 | 2.149 | 0.391 | 0.936 | 0.835 | 36.97 | `VALID` |
| `gappy_pod` | `qr_pivoting` | `noisy` | 16/16 | 0.170 | 0.018 | 0.251 | 0.328 | 0.918 | -1.150 | 11.59 | `VALID` |
| `idw` | `rooftop_perimeter` | `drop30` | 11/16 | 2.123 | 0.218 | 3.681 | 0.164 | 0.924 | 1.050 | 26.59 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 11/16 | 2.647 | 0.272 | 3.286 | 0.388 | 0.745 | 2.314 | 13.65 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 11/16 | 2.252 | 0.232 | 3.888 | 0.077 | 0.957 | 0.627 | 529.94 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 11/16 | 0.166 | 0.017 | 0.256 | 0.342 | 0.965 | -1.417 | 6.95 | `DEGRADED` |
| `gappy_pod_robust` | `rooftop_perimeter` | `drop30` | 11/16 | 0.166 | 0.017 | 0.256 | 0.342 | 0.965 | -1.417 | 7.37 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `drop30` | 11/16 | 0.166 | 0.017 | 0.256 | 0.342 | 0.967 | -1.411 | 10.74 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 4.694 | 0.483 | 5.685 | 1.542 | 0.948 | 2.568 | 31.33 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 13.029 | 1.341 | 17.222 | 3.722 | 0.635 | 10.611 | 14.54 | `VALID` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 5.524 | 0.568 | 6.207 | 2.110 | 0.956 | 3.190 | 778.05 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 1.764 | 0.181 | 2.727 | 0.981 | 0.329 | 28.206 | 12.35 | `VALID` |
| `gappy_pod_robust` | `rooftop_perimeter` | `stuck_spike` | 14/16 | 1.244 | 0.128 | 1.100 | 0.390 | 0.392 | 27.211 | 18.66 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `stuck_spike` | 11/16 | 0.207 | 0.021 | 0.275 | 0.351 | 0.977 | -1.165 | 10.20 | `DEGRADED` |
