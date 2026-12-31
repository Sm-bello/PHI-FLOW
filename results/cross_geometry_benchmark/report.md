# PHI-FLOW Cross-Geometry Reconstruction Benchmark

> **Evidence label:** Results evaluated on `SYNTHETIC_ANALYTICAL_BASELINE` (unless marked otherwise). This verifies pipeline correctness, sensor-fault handling, and uncertainty calibration — it does **not** constitute wind-tunnel validation or aviation certification.

| Method | Placement | Fault Scenario | Sensors (used/tot) | RMSE (m/s) | NRMSE | Wake RMSE | Div Res | PICP@95 | NLL | Latency (ms) | Validity |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `idw` | `rooftop_perimeter` | `clean` | 8/8 | 2.209 | 0.227 | 3.875 | 0.212 | 0.932 | 51.533 | 70.79 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `clean` | 8/8 | 2.986 | 0.307 | 3.773 | 0.798 | 0.695 | 3.564 | 23.39 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `clean` | 8/8 | 2.279 | 0.235 | 4.035 | 0.026 | 0.956 | 7.115 | 2232.15 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `clean` | 8/8 | 0.625 | 0.064 | 0.457 | 0.404 | 0.497 | 51.640 | 10.83 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `clean` | 6/8 | 0.471 | 0.048 | 0.489 | 0.420 | 0.556 | 16.881 | 13.66 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `noisy` | 8/8 | 2.231 | 0.230 | 3.834 | 0.212 | 0.936 | 1.157 | 18.83 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `noisy` | 8/8 | 3.138 | 0.323 | 4.025 | 0.809 | 0.613 | 3.906 | 11.72 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `noisy` | 8/8 | 2.280 | 0.235 | 3.976 | 0.056 | 0.963 | 0.617 | 391.64 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 8/8 | 0.541 | 0.056 | 0.456 | 0.408 | 0.639 | 2.378 | 8.25 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 6/8 | 0.513 | 0.053 | 0.456 | 0.399 | 0.606 | 6.799 | 22.00 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `drop30` | 6/8 | 2.307 | 0.237 | 4.072 | 0.225 | 0.942 | 0.958 | 16.40 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 6/8 | 9.017 | 0.928 | 9.199 | 2.005 | 0.459 | 13.228 | 12.32 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 6/8 | 2.315 | 0.238 | 4.202 | 0.006 | 0.962 | 0.285 | 468.48 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 6/8 | 0.453 | 0.047 | 0.439 | 0.401 | 0.463 | 0.699 | 9.15 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `drop30` | 6/8 | 0.453 | 0.047 | 0.439 | 0.401 | 0.387 | 4.144 | 12.24 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 6.685 | 0.688 | 8.213 | 1.636 | 0.946 | 3.421 | 19.01 | `ABSTAIN` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 27.165 | 2.795 | 23.698 | 5.237 | 0.199 | 22.851 | 10.68 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 4.701 | 0.484 | 4.837 | 1.062 | 0.999 | 2.948 | 536.64 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 2.771 | 0.285 | 2.048 | 0.495 | 0.580 | 96.540 | 9.40 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `stuck_spike` | 6/8 | 3.054 | 0.314 | 2.272 | 0.549 | 0.618 | 9.505 | 10.42 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `clean` | 16/16 | 2.088 | 0.215 | 3.781 | 0.222 | 0.911 | 51.619 | 36.42 | `VALID` |
| `rbf` | `rooftop_perimeter` | `clean` | 16/16 | 2.507 | 0.258 | 2.926 | 0.632 | 0.760 | 2.245 | 15.42 | `VALID` |
| `gp` | `rooftop_perimeter` | `clean` | 16/16 | 2.291 | 0.236 | 4.106 | 0.027 | 0.950 | 7.692 | 641.67 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `clean` | 16/16 | 0.330 | 0.034 | 0.390 | 0.395 | 0.589 | 13.611 | 39.09 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `clean` | 9/16 | 0.180 | 0.019 | 0.274 | 0.312 | 0.966 | -2.330 | 9.91 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `noisy` | 16/16 | 2.086 | 0.215 | 3.723 | 0.234 | 0.915 | 1.104 | 83.10 | `VALID` |
| `rbf` | `rooftop_perimeter` | `noisy` | 16/16 | 2.710 | 0.279 | 3.052 | 0.654 | 0.773 | 2.428 | 26.02 | `VALID` |
| `gp` | `rooftop_perimeter` | `noisy` | 16/16 | 2.281 | 0.235 | 4.047 | 0.069 | 0.959 | 0.479 | 1038.69 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 16/16 | 0.293 | 0.030 | 0.391 | 0.394 | 0.658 | 0.090 | 28.22 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 14/16 | 0.311 | 0.032 | 0.474 | 0.402 | 0.612 | 3.912 | 15.65 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `drop30` | 11/16 | 2.359 | 0.243 | 4.446 | 0.172 | 0.928 | 0.940 | 32.24 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 11/16 | 3.597 | 0.370 | 5.057 | 0.732 | 0.632 | 3.856 | 16.05 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 11/16 | 2.422 | 0.249 | 4.526 | 0.068 | 0.955 | 0.566 | 760.78 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 11/16 | 0.335 | 0.034 | 0.504 | 0.411 | 0.858 | -0.149 | 9.20 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `drop30` | 10/16 | 0.343 | 0.035 | 0.553 | 0.406 | 0.836 | 2.438 | 16.18 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 4.858 | 0.500 | 6.157 | 1.650 | 0.951 | 2.578 | 64.35 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 12.769 | 1.314 | 16.422 | 3.919 | 0.624 | 10.643 | 17.18 | `VALID` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 6.079 | 0.626 | 7.100 | 2.342 | 0.941 | 3.450 | 840.66 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 1.386 | 0.143 | 1.898 | 0.716 | 0.563 | 38.043 | 10.13 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `stuck_spike` | 11/16 | 0.342 | 0.035 | 0.555 | 0.392 | 0.854 | 1.734 | 30.97 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `clean` | 32/32 | 2.036 | 0.209 | 3.757 | 0.203 | 0.874 | 51.938 | 109.68 | `VALID` |
| `rbf` | `rooftop_perimeter` | `clean` | 32/32 | 1.177 | 0.121 | 1.828 | 0.490 | 0.881 | 0.714 | 23.59 | `VALID` |
| `gp` | `rooftop_perimeter` | `clean` | 32/32 | 1.434 | 0.148 | 2.763 | 0.086 | 0.951 | 7.968 | 819.48 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `clean` | 32/32 | 0.276 | 0.028 | 0.402 | 0.395 | 0.600 | 8.768 | 7.60 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `clean` | 24/32 | 0.157 | 0.016 | 0.237 | 0.338 | 0.858 | 0.613 | 13.30 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `noisy` | 32/32 | 2.054 | 0.211 | 3.791 | 0.211 | 0.884 | 1.384 | 81.97 | `VALID` |
| `rbf` | `rooftop_perimeter` | `noisy` | 32/32 | 1.288 | 0.133 | 1.951 | 0.487 | 0.887 | 0.996 | 22.62 | `VALID` |
| `gp` | `rooftop_perimeter` | `noisy` | 32/32 | 1.498 | 0.154 | 2.851 | 0.143 | 0.953 | 0.363 | 782.22 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 32/32 | 0.304 | 0.031 | 0.429 | 0.403 | 0.627 | 0.880 | 15.50 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 30/32 | 0.264 | 0.027 | 0.389 | 0.388 | 0.600 | 3.081 | 13.47 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `drop30` | 22/32 | 2.182 | 0.224 | 4.100 | 0.175 | 0.891 | 1.237 | 53.01 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 22/32 | 1.465 | 0.151 | 2.399 | 0.517 | 0.899 | 1.048 | 17.06 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 22/32 | 2.343 | 0.241 | 4.304 | 0.087 | 0.951 | 0.585 | 593.31 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 22/32 | 0.334 | 0.034 | 0.514 | 0.412 | 0.847 | 0.131 | 8.90 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `drop30` | 21/32 | 0.336 | 0.035 | 0.538 | 0.405 | 0.632 | 4.046 | 12.08 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 2.525 | 0.260 | 3.783 | 0.897 | 0.960 | 1.755 | 67.09 | `VALID` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 8.261 | 0.850 | 9.161 | 3.476 | 0.449 | 10.178 | 20.11 | `VALID` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 2.251 | 0.232 | 3.695 | 0.063 | 1.000 | 2.355 | 1041.26 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 0.531 | 0.055 | 0.618 | 0.408 | 0.394 | 8.158 | 9.25 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `stuck_spike` | 26/32 | 0.278 | 0.029 | 0.386 | 0.388 | 0.409 | 3.477 | 12.20 | `DEGRADED` |
| `idw` | `random` | `clean` | 16/16 | 2.458 | 0.253 | 2.514 | 0.273 | 0.886 | 7.658 | 29.79 | `VALID` |
| `rbf` | `random` | `clean` | 16/16 | 1.453 | 0.150 | 1.438 | 0.256 | 0.898 | 0.335 | 14.10 | `VALID` |
| `gp` | `random` | `clean` | 16/16 | 1.386 | 0.143 | 1.486 | 0.223 | 0.905 | 3.700 | 385.92 | `VALID` |
| `gappy_pod` | `random` | `clean` | 16/16 | 0.144 | 0.015 | 0.182 | 0.311 | 0.794 | -0.166 | 13.17 | `VALID` |
| `gappy_pod_fault_aware` | `random` | `clean` | 14/16 | 0.162 | 0.017 | 0.233 | 0.312 | 0.825 | 5.025 | 14.02 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `clean` | 8/8 | 3.374 | 0.347 | 2.981 | 0.264 | 0.827 | 7.039 | 19.35 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `clean` | 8/8 | 2.304 | 0.237 | 1.748 | 0.523 | 0.657 | 2.450 | 9.82 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `clean` | 8/8 | 3.383 | 0.348 | 3.351 | 0.306 | 0.753 | 12.606 | 729.22 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `clean` | 8/8 | 1.574 | 0.162 | 1.032 | 0.575 | 0.466 | 336.567 | 6.91 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `clean` | 6/8 | 0.896 | 0.092 | 0.966 | 0.681 | 0.598 | 15.820 | 8.24 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `noisy` | 8/8 | 3.426 | 0.353 | 2.899 | 0.263 | 0.859 | 1.876 | 19.88 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `noisy` | 8/8 | 2.025 | 0.208 | 1.613 | 0.491 | 0.731 | 1.889 | 12.36 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `noisy` | 8/8 | 3.413 | 0.351 | 3.268 | 0.310 | 0.956 | 0.986 | 515.24 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 8/8 | 1.661 | 0.171 | 1.047 | 0.569 | 0.533 | 35.882 | 6.77 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 6/8 | 0.933 | 0.096 | 0.979 | 0.675 | 0.387 | 27.655 | 7.51 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `drop30` | 6/8 | 3.273 | 0.337 | 3.066 | 0.296 | 0.901 | 1.701 | 12.92 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 6/8 | 4.381 | 0.451 | 3.798 | 0.634 | 0.496 | 4.029 | 12.26 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 6/8 | 3.197 | 0.329 | 3.465 | 0.397 | 0.958 | 0.961 | 511.11 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 6/8 | 1.760 | 0.181 | 1.062 | 0.554 | 0.539 | 33.594 | 10.27 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `drop30` | 6/8 | 1.760 | 0.181 | 1.062 | 0.554 | 0.520 | 50.231 | 10.55 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 6.306 | 0.649 | 5.084 | 1.093 | 0.957 | 3.108 | 19.56 | `ABSTAIN` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 29.197 | 3.005 | 26.060 | 8.163 | 0.186 | 22.481 | 12.14 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 5.604 | 0.577 | 4.504 | 0.700 | 1.000 | 2.953 | 295.75 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 5.034 | 0.518 | 2.831 | 1.333 | 0.286 | 309.723 | 8.64 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `stuck_spike` | 6/8 | 3.482 | 0.358 | 1.781 | 0.639 | 0.540 | 28.247 | 9.18 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `clean` | 16/16 | 2.914 | 0.300 | 3.356 | 0.343 | 0.823 | 5.328 | 38.59 | `VALID` |
| `rbf` | `rooftop_perimeter` | `clean` | 16/16 | 3.281 | 0.338 | 1.793 | 0.581 | 0.705 | 2.758 | 14.98 | `VALID` |
| `gp` | `rooftop_perimeter` | `clean` | 16/16 | 3.196 | 0.329 | 3.807 | 0.055 | 0.958 | 0.764 | 492.18 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `clean` | 16/16 | 0.970 | 0.100 | 1.010 | 0.634 | 0.477 | 136.233 | 8.32 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `clean` | 6/16 | 0.750 | 0.077 | 0.968 | 0.756 | 0.494 | 96.972 | 12.10 | `ABSTAIN` |
| `idw` | `rooftop_perimeter` | `noisy` | 16/16 | 2.951 | 0.304 | 3.301 | 0.338 | 0.853 | 1.478 | 39.18 | `VALID` |
| `rbf` | `rooftop_perimeter` | `noisy` | 16/16 | 3.048 | 0.314 | 1.682 | 0.602 | 0.746 | 2.267 | 19.05 | `VALID` |
| `gp` | `rooftop_perimeter` | `noisy` | 16/16 | 3.221 | 0.331 | 3.751 | 0.058 | 0.968 | 0.809 | 466.28 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 16/16 | 1.043 | 0.107 | 1.014 | 0.623 | 0.529 | 27.169 | 8.15 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 10/16 | 0.812 | 0.084 | 1.003 | 0.687 | 0.364 | 29.567 | 13.24 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `drop30` | 11/16 | 2.860 | 0.294 | 4.029 | 0.344 | 0.873 | 1.410 | 29.95 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 11/16 | 2.793 | 0.287 | 2.207 | 0.448 | 0.744 | 2.115 | 13.68 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 11/16 | 3.052 | 0.314 | 4.256 | 0.083 | 0.959 | 0.811 | 645.49 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 11/16 | 0.971 | 0.100 | 1.215 | 0.651 | 0.393 | 17.853 | 17.97 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `drop30` | 7/16 | 0.826 | 0.085 | 1.033 | 0.671 | 0.371 | 22.001 | 19.46 | `ABSTAIN` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 4.330 | 0.446 | 4.325 | 1.215 | 0.970 | 2.479 | 62.98 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 9.518 | 0.979 | 10.340 | 3.131 | 0.557 | 7.192 | 16.54 | `VALID` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 4.356 | 0.448 | 4.392 | 0.904 | 0.992 | 2.743 | 538.87 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 1.567 | 0.161 | 1.665 | 1.251 | 0.313 | 54.584 | 8.67 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `stuck_spike` | 7/16 | 0.816 | 0.084 | 1.064 | 0.669 | 0.384 | 15.544 | 12.34 | `ABSTAIN` |
| `idw` | `rooftop_perimeter` | `clean` | 32/32 | 2.556 | 0.263 | 3.968 | 0.317 | 0.825 | 4.833 | 77.62 | `VALID` |
| `rbf` | `rooftop_perimeter` | `clean` | 32/32 | 2.265 | 0.233 | 1.874 | 0.568 | 0.821 | 1.376 | 21.41 | `VALID` |
| `gp` | `rooftop_perimeter` | `clean` | 32/32 | 1.681 | 0.173 | 2.280 | 0.344 | 0.951 | 0.537 | 659.06 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `clean` | 32/32 | 0.680 | 0.070 | 0.974 | 0.746 | 0.508 | 68.370 | 8.40 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `clean` | 10/32 | 0.634 | 0.065 | 1.007 | 0.818 | 0.650 | 55.765 | 15.20 | `ABSTAIN` |
| `idw` | `rooftop_perimeter` | `noisy` | 32/32 | 2.562 | 0.264 | 3.986 | 0.324 | 0.857 | 1.324 | 78.17 | `VALID` |
| `rbf` | `rooftop_perimeter` | `noisy` | 32/32 | 2.252 | 0.232 | 1.987 | 0.569 | 0.856 | 1.350 | 25.99 | `VALID` |
| `gp` | `rooftop_perimeter` | `noisy` | 32/32 | 1.734 | 0.178 | 2.344 | 0.392 | 0.969 | 0.531 | 844.88 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 32/32 | 0.672 | 0.069 | 0.975 | 0.760 | 0.558 | 20.071 | 7.88 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 20/32 | 0.632 | 0.065 | 1.019 | 0.854 | 0.736 | 25.456 | 10.81 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `drop30` | 22/32 | 2.612 | 0.269 | 4.412 | 0.305 | 0.864 | 1.380 | 56.12 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 22/32 | 2.638 | 0.271 | 3.240 | 0.584 | 0.774 | 1.862 | 19.31 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 22/32 | 2.524 | 0.260 | 4.220 | 0.509 | 0.934 | 0.684 | 503.05 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 22/32 | 0.705 | 0.073 | 0.975 | 0.767 | 0.578 | 16.626 | 8.01 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `drop30` | 15/32 | 0.637 | 0.066 | 1.031 | 0.875 | 0.750 | 21.302 | 11.09 | `ABSTAIN` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 3.186 | 0.328 | 3.809 | 0.960 | 0.944 | 1.959 | 66.49 | `VALID` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 7.819 | 0.805 | 7.487 | 3.407 | 0.711 | 8.744 | 20.66 | `VALID` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 3.081 | 0.317 | 3.776 | 1.211 | 0.996 | 2.383 | 653.64 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 1.533 | 0.158 | 1.778 | 0.861 | 0.322 | 90.687 | 17.89 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `stuck_spike` | 18/32 | 0.642 | 0.066 | 1.029 | 0.866 | 0.582 | 25.062 | 11.25 | `DEGRADED` |
| `idw` | `random` | `clean` | 16/16 | 3.086 | 0.318 | 3.729 | 0.380 | 0.819 | 1.812 | 47.46 | `VALID` |
| `rbf` | `random` | `clean` | 16/16 | 2.153 | 0.222 | 2.387 | 0.459 | 0.767 | 1.451 | 15.64 | `VALID` |
| `gp` | `random` | `clean` | 16/16 | 2.617 | 0.269 | 2.537 | 0.481 | 0.830 | 0.918 | 597.74 | `VALID` |
| `gappy_pod` | `random` | `clean` | 16/16 | 0.673 | 0.069 | 1.096 | 0.946 | 0.406 | 47.433 | 11.15 | `VALID` |
| `gappy_pod_fault_aware` | `random` | `clean` | 7/16 | 0.637 | 0.066 | 1.027 | 0.864 | 0.716 | 30.408 | 14.44 | `ABSTAIN` |
| `idw` | `rooftop_perimeter` | `clean` | 8/8 | 3.453 | 0.344 | 2.483 | 0.164 | 0.902 | 1.757 | 27.00 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `clean` | 8/8 | 4.338 | 0.433 | 4.345 | 0.827 | 0.450 | 4.883 | 11.96 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `clean` | 8/8 | 3.608 | 0.360 | 2.693 | 0.112 | 0.946 | 1.102 | 503.25 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `clean` | 8/8 | 0.326 | 0.032 | 0.431 | 0.646 | 0.577 | 11.089 | 8.96 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `clean` | 6/8 | 0.315 | 0.031 | 0.445 | 0.638 | 0.428 | 16.554 | 12.26 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `noisy` | 8/8 | 3.501 | 0.349 | 2.449 | 0.159 | 0.902 | 1.699 | 22.43 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `noisy` | 8/8 | 4.158 | 0.415 | 3.988 | 0.634 | 0.572 | 3.603 | 12.80 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `noisy` | 8/8 | 3.651 | 0.364 | 2.642 | 0.086 | 0.914 | 1.112 | 614.67 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 8/8 | 0.300 | 0.030 | 0.418 | 0.637 | 0.860 | -0.394 | 8.30 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 6/8 | 0.333 | 0.033 | 0.438 | 0.631 | 0.564 | 3.539 | 11.57 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `drop30` | 6/8 | 3.096 | 0.309 | 2.870 | 0.183 | 0.930 | 1.516 | 13.92 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 6/8 | 5.618 | 0.560 | 6.601 | 0.574 | 0.498 | 5.039 | 11.82 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 6/8 | 3.245 | 0.324 | 2.966 | 0.282 | 0.976 | 0.973 | 689.13 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 6/8 | 0.446 | 0.045 | 0.491 | 0.634 | 0.629 | 0.573 | 8.37 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `drop30` | 6/8 | 0.446 | 0.045 | 0.491 | 0.634 | 0.533 | 9.244 | 14.95 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 6.775 | 0.676 | 5.132 | 1.013 | 0.955 | 3.232 | 14.71 | `ABSTAIN` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 27.740 | 2.767 | 24.273 | 6.685 | 0.198 | 19.231 | 16.16 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 6.003 | 0.599 | 4.374 | 0.752 | 0.999 | 2.989 | 532.19 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 8/8 | 4.052 | 0.404 | 2.038 | 0.365 | 0.590 | 122.049 | 7.07 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `stuck_spike` | 6/8 | 2.452 | 0.245 | 1.378 | 0.574 | 0.643 | 8.488 | 10.23 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `clean` | 16/16 | 3.677 | 0.367 | 2.405 | 0.179 | 0.843 | 2.068 | 32.02 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `clean` | 16/16 | 3.859 | 0.385 | 3.666 | 0.772 | 0.539 | 4.836 | 15.30 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `clean` | 16/16 | 3.782 | 0.377 | 2.418 | 0.367 | 0.865 | 1.195 | 979.33 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `clean` | 16/16 | 0.380 | 0.038 | 0.384 | 0.673 | 0.590 | 17.631 | 22.84 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `clean` | 6/16 | 0.281 | 0.028 | 0.374 | 0.657 | 0.393 | 22.285 | 38.02 | `ABSTAIN` |
| `idw` | `rooftop_perimeter` | `noisy` | 16/16 | 3.733 | 0.372 | 2.388 | 0.171 | 0.821 | 2.231 | 95.50 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `noisy` | 16/16 | 3.387 | 0.338 | 3.409 | 0.692 | 0.635 | 3.302 | 35.39 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `noisy` | 16/16 | 3.833 | 0.382 | 2.385 | 0.348 | 0.843 | 1.288 | 756.82 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 16/16 | 0.279 | 0.028 | 0.368 | 0.658 | 0.847 | -0.280 | 9.38 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 13/16 | 0.250 | 0.025 | 0.350 | 0.659 | 0.743 | 3.849 | 12.26 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `drop30` | 11/16 | 3.462 | 0.345 | 2.589 | 0.199 | 0.901 | 1.758 | 29.36 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 11/16 | 4.145 | 0.413 | 4.148 | 1.242 | 0.423 | 4.818 | 16.14 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 11/16 | 3.599 | 0.359 | 2.643 | 0.198 | 0.924 | 1.147 | 549.08 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 11/16 | 0.283 | 0.028 | 0.374 | 0.657 | 0.871 | -0.385 | 7.64 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `drop30` | 9/16 | 0.266 | 0.026 | 0.374 | 0.649 | 0.752 | 3.059 | 9.64 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 5.082 | 0.507 | 3.379 | 0.876 | 0.959 | 2.713 | 29.83 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 22.813 | 2.275 | 20.734 | 4.389 | 0.314 | 21.227 | 14.61 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 5.020 | 0.501 | 3.405 | 1.163 | 0.998 | 2.736 | 607.61 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 16/16 | 2.504 | 0.250 | 3.479 | 1.110 | 0.343 | 94.234 | 7.98 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `stuck_spike` | 8/16 | 0.247 | 0.025 | 0.336 | 0.668 | 0.821 | 0.154 | 11.44 | `ABSTAIN` |
| `idw` | `rooftop_perimeter` | `clean` | 32/32 | 3.141 | 0.313 | 2.558 | 0.274 | 0.849 | 1.717 | 71.27 | `VALID` |
| `rbf` | `rooftop_perimeter` | `clean` | 32/32 | 2.128 | 0.212 | 2.061 | 0.577 | 0.730 | 2.009 | 18.77 | `VALID` |
| `gp` | `rooftop_perimeter` | `clean` | 32/32 | 2.326 | 0.232 | 2.171 | 0.429 | 0.981 | 0.737 | 873.05 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `clean` | 32/32 | 0.384 | 0.038 | 0.349 | 0.688 | 0.414 | 20.330 | 8.10 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `clean` | 6/32 | 0.288 | 0.029 | 0.345 | 0.695 | 0.562 | 23.211 | 11.23 | `ABSTAIN` |
| `idw` | `rooftop_perimeter` | `noisy` | 32/32 | 3.146 | 0.314 | 2.599 | 0.283 | 0.856 | 1.778 | 82.06 | `VALID` |
| `rbf` | `rooftop_perimeter` | `noisy` | 32/32 | 2.143 | 0.214 | 2.113 | 0.629 | 0.790 | 1.721 | 20.73 | `VALID` |
| `gp` | `rooftop_perimeter` | `noisy` | 32/32 | 2.383 | 0.238 | 2.210 | 0.444 | 0.979 | 0.838 | 829.14 | `VALID` |
| `gappy_pod` | `rooftop_perimeter` | `noisy` | 32/32 | 0.393 | 0.039 | 0.343 | 0.695 | 0.650 | 3.003 | 8.62 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `noisy` | 21/32 | 0.314 | 0.031 | 0.331 | 0.699 | 0.584 | 8.397 | 15.90 | `DEGRADED` |
| `idw` | `rooftop_perimeter` | `drop30` | 22/32 | 2.914 | 0.291 | 2.943 | 0.261 | 0.875 | 1.761 | 55.03 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `drop30` | 22/32 | 2.592 | 0.258 | 2.114 | 0.702 | 0.743 | 2.131 | 15.90 | `DEGRADED` |
| `gp` | `rooftop_perimeter` | `drop30` | 22/32 | 2.493 | 0.249 | 2.395 | 0.342 | 0.982 | 0.862 | 556.29 | `DEGRADED` |
| `gappy_pod` | `rooftop_perimeter` | `drop30` | 22/32 | 0.325 | 0.032 | 0.341 | 0.684 | 0.669 | 1.022 | 6.76 | `DEGRADED` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `drop30` | 16/32 | 0.251 | 0.025 | 0.329 | 0.687 | 0.427 | 4.863 | 10.49 | `ABSTAIN` |
| `idw` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 3.978 | 0.397 | 4.014 | 0.852 | 0.923 | 2.431 | 68.94 | `DEGRADED` |
| `rbf` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 9.847 | 0.982 | 13.627 | 2.199 | 0.590 | 10.944 | 20.10 | `VALID` |
| `gp` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 3.935 | 0.392 | 4.017 | 1.484 | 0.992 | 2.465 | 873.78 | `ABSTAIN` |
| `gappy_pod` | `rooftop_perimeter` | `stuck_spike` | 32/32 | 0.552 | 0.055 | 0.657 | 0.627 | 0.576 | 8.176 | 6.92 | `VALID` |
| `gappy_pod_fault_aware` | `rooftop_perimeter` | `stuck_spike` | 18/32 | 0.277 | 0.028 | 0.320 | 0.693 | 0.602 | 4.716 | 10.09 | `DEGRADED` |
| `idw` | `random` | `clean` | 16/16 | 2.502 | 0.250 | 3.912 | 0.289 | 0.865 | 3.934 | 37.61 | `VALID` |
| `rbf` | `random` | `clean` | 16/16 | 1.793 | 0.179 | 2.249 | 0.229 | 0.859 | 0.715 | 15.46 | `VALID` |
| `gp` | `random` | `clean` | 16/16 | 2.045 | 0.204 | 2.680 | 0.274 | 0.802 | 1.905 | 394.75 | `VALID` |
| `gappy_pod` | `random` | `clean` | 16/16 | 0.238 | 0.024 | 0.353 | 0.708 | 0.662 | 4.527 | 8.64 | `VALID` |
| `gappy_pod_fault_aware` | `random` | `clean` | 11/16 | 0.317 | 0.032 | 0.510 | 0.755 | 0.648 | 22.844 | 14.55 | `DEGRADED` |

## Cross-geometry comparison (N = 16, rooftop_perimeter, clean)

Region-wise RMSE, PICP@95, MPIW@95 and validity flag for each method on each geometry.

| Geometry | Method | Wake RMSE (m/s) | Mid RMSE (m/s) | Free RMSE (m/s) | NRMSE | PICP@95 | MPIW@95 | Validity |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `isolated_building` | `gappy_pod` | 0.390 | 0.318 | 0.282 | 0.034 | 0.589 | 0.127 | `VALID` |
| `isolated_building` | `gappy_pod_fault_aware` | 0.274 | 0.145 | 0.109 | 0.019 | 0.966 | 0.185 | `DEGRADED` |
| `isolated_building` | `gp` | 4.106 | 0.861 | 1.624 | 0.236 | 0.950 | 2.786 | `VALID` |
| `isolated_building` | `idw` | 3.781 | 0.775 | 1.384 | 0.215 | 0.911 | 1.876 | `VALID` |
| `isolated_building` | `rbf` | 2.926 | 2.310 | 2.432 | 0.258 | 0.760 | 1.329 | `VALID` |
| **isolated_building** | **best (wake)** | **0.274 | - | - | 0.019 | 0.966 | 0.185 | `DEGRADED` (`gappy_pod_fault_aware`) |

| `urban_canyon` | `gappy_pod` | 1.010 | 0.933 | 1.001 | 0.100 | 0.477 | 0.128 | `VALID` |
| `urban_canyon` | `gappy_pod_fault_aware` | 0.968 | 0.675 | 0.636 | 0.077 | 0.494 | 0.112 | `ABSTAIN` |
| `urban_canyon` | `gp` | 3.807 | 2.488 | 3.739 | 0.329 | 0.958 | 3.973 | `VALID` |
| `urban_canyon` | `idw` | 3.356 | 2.321 | 3.454 | 0.300 | 0.823 | 2.622 | `VALID` |
| `urban_canyon` | `rbf` | 1.793 | 2.688 | 5.038 | 0.338 | 0.705 | 1.659 | `VALID` |
| **urban_canyon** | **best (wake)** | **0.968 | - | - | 0.077 | 0.494 | 0.112 | `ABSTAIN` (`gappy_pod_fault_aware`) |

| `building_cluster` | `gappy_pod` | 0.384 | 0.365 | 0.404 | 0.038 | 0.590 | 0.129 | `DEGRADED` |
| `building_cluster` | `gappy_pod_fault_aware` | 0.374 | 0.253 | 0.221 | 0.028 | 0.393 | 0.082 | `ABSTAIN` |
| `building_cluster` | `gp` | 2.418 | 3.624 | 5.003 | 0.377 | 0.865 | 4.026 | `DEGRADED` |
| `building_cluster` | `idw` | 2.405 | 3.563 | 4.781 | 0.367 | 0.843 | 3.538 | `DEGRADED` |
| `building_cluster` | `rbf` | 3.666 | 3.867 | 4.026 | 0.385 | 0.539 | 1.956 | `DEGRADED` |
| **building_cluster** | **best (wake)** | **0.374 | - | - | 0.028 | 0.393 | 0.082 | `ABSTAIN` (`gappy_pod_fault_aware`) |

### Best method by wake-region RMSE

- **isolated_building**: `gappy_pod_fault_aware` (wake RMSE 0.274 m/s, validity `DEGRADED`)
- **urban_canyon**: `gappy_pod_fault_aware` (wake RMSE 0.968 m/s, validity `ABSTAIN`)
- **building_cluster**: `gappy_pod_fault_aware` (wake RMSE 0.374 m/s, validity `ABSTAIN`)

> **Evidence label:** All results are on `SYNTHETIC_ANALYTICAL_BASELINE` fields. Cross-geometry differences reflect sensor coverage and flow complexity (canyon vortex, cluster interference wakes), not converged CFD or experimental data.
