# PHI-FLOW Foundation Benchmark Report

> **Evidence label:** Results evaluated on `SYNTHETIC_ANALYTICAL_BASELINE` (unless marked otherwise). This verifies pipeline correctness, sensor-fault handling, and uncertainty calibration — it does **not** constitute wind-tunnel validation or aviation certification.

| Method | Placement | Fault Scenario | Sensors (used/tot) | RMSE (m/s) | NRMSE | Wake RMSE | Div Res | PICP@95 | NLL | Latency (ms) | Validity |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `idw` | `rooftop_perimeter` | `noisy` | 8/8 | 2.317 | 0.238 | 2.709 | 0.162 | 0.901 | 1.405 | 27.20 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `noisy` | 8/8 | 3.158 | 0.325 | 2.606 | 1.219 | 0.547 | 4.860 | 28.33 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `noisy` | 8/8 | 2.444 | 0.251 | 2.866 | 0.086 | 0.963 | 0.819 | 678.17 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 8/8 | 0.267 | 0.027 | 0.319 | 0.359 | 0.956 | -0.890 | 22.83 | `DEGRADED` |
| `gappy_pod_robust` | `rooftop_perimeter` | `noisy` | 8/8 | 0.267 | 0.027 | 0.319 | 0.359 | 0.956 | -0.890 | 11.72 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `noisy` | 16/16 | 2.026 | 0.208 | 3.076 | 0.191 | 0.896 | 1.290 | 41.05 | `VALID` |
| `rbf` | `rooftop_perimeter` | `noisy` | 16/16 | 2.197 | 0.226 | 2.402 | 0.406 | 0.832 | 1.753 | 20.72 | `VALID` |
| `gp` | `rooftop_perimeter` | `noisy` | 16/16 | 2.258 | 0.232 | 3.474 | 0.082 | 0.958 | 0.619 | 636.73 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 16/16 | 0.138 | 0.014 | 0.223 | 0.346 | 0.966 | -1.558 | 6.33 | `VALID` |
| `gappy_pod_robust` | `rooftop_perimeter` | `noisy` | 16/16 | 0.138 | 0.014 | 0.223 | 0.346 | 0.966 | -1.558 | 11.81 | `VALID` |
| `idw` | `rooftop_perimeter` | `noisy` | 32/32 | 1.955 | 0.201 | 3.445 | 0.196 | 0.867 | 1.475 | 83.76 | `VALID` |
| `rbf` | `rooftop_perimeter` | `noisy` | 32/32 | 1.216 | 0.125 | 1.903 | 0.492 | 0.871 | 0.993 | 26.06 | `VALID` |
| `gp` | `rooftop_perimeter` | `noisy` | 32/32 | 1.167 | 0.120 | 2.193 | 0.108 | 0.950 | 0.358 | 748.65 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 32/32 | 0.155 | 0.016 | 0.223 | 0.353 | 0.947 | -1.376 | 12.89 | `VALID` |
| `gappy_pod_robust` | `rooftop_perimeter` | `noisy` | 32/32 | 0.155 | 0.016 | 0.223 | 0.353 | 0.947 | -1.376 | 11.59 | `VALID` |
| `idw` | `random` | `noisy` | 16/16 | 2.052 | 0.211 | 3.725 | 0.219 | 0.935 | 0.529 | 43.12 | `VALID` |
| `gappy_pod` | `random` | `noisy` | 16/16 | 0.220 | 0.023 | 0.346 | 0.371 | 0.976 | -1.403 | 11.51 | `VALID` |
| `idw` | `qr_pivoting` | `noisy` | 16/16 | 2.382 | 0.245 | 2.149 | 0.391 | 0.936 | 0.835 | 47.15 | `VALID` |
| `gappy_pod` | `qr_pivoting` | `noisy` | 16/16 | 0.170 | 0.018 | 0.251 | 0.328 | 0.918 | -1.150 | 18.85 | `VALID` |
| `idw` | `rooftop_perimeter` | `drop30` | 11/16 | 2.123 | 0.218 | 3.681 | 0.164 | 0.924 | 1.050 | 28.83 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 11/16 | 2.647 | 0.272 | 3.286 | 0.388 | 0.745 | 2.314 | 17.57 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 11/16 | 2.252 | 0.232 | 3.888 | 0.077 | 0.957 | 0.627 | 634.95 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 11/16 | 0.166 | 0.017 | 0.256 | 0.342 | 0.965 | -1.417 | 10.27 | `DEGRADED` |
| `gappy_pod_robust` | `rooftop_perimeter` | `drop30` | 11/16 | 0.166 | 0.017 | 0.256 | 0.342 | 0.965 | -1.417 | 12.51 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 4.694 | 0.483 | 5.685 | 1.542 | 0.948 | 2.568 | 40.16 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 13.029 | 1.341 | 17.222 | 3.722 | 0.635 | 10.611 | 16.40 | `VALID` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 5.524 | 0.568 | 6.207 | 2.110 | 0.956 | 3.190 | 807.94 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 1.764 | 0.181 | 2.727 | 0.981 | 0.329 | 28.206 | 12.66 | `VALID` |
| `gappy_pod_robust` | `rooftop_perimeter` | `stuck_spike` | 14/16 | 1.244 | 0.128 | 1.100 | 0.390 | 0.392 | 27.211 | 13.26 | `VALID` |
