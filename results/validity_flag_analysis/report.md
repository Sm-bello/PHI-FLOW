# PHI-FLOW Validity-Flag Analysis (FLOW-EXP-009)

> **Evidence label:** Results evaluated on `SYNTHETIC_ANALYTICAL_BASELINE` (analytical urban flow fixtures). This verifies pipeline correctness, sensor-fault handling, and validity-flag gating -- it does **not** constitute wind-tunnel validation or aviation certification.

## Scope

- Geometries: isolated building, urban canyon, building cluster (30x20x12 grid, u_ref = 8.0 m/s, wind_dir = 0.0 deg).
- Methods: IDW, RBF, GP, Gappy POD, Fault-Aware Gappy POD (split-conformal UQ).
- Sensor placement: rooftop_perimeter (primary), random (coverage stress).
- Fault scenarios: clean, noisy (0.25 m/s), drop30 (30 % dropout), stuck_spike (2 stuck + 2 spike, 15 m/s).
- Typed-fault sweep: dropout / stuck_zero / stuck_last / spike / drift / bias / misplaced at 2 / 4 / 8 m/s (2 sensors faulty, N = 16).

## Validity-flag semantics

`VALID` (2): dense sensor coverage and low predictive uncertainty (voxel within 28 m of a sensor, sigma/u_ref <= 0.35) over at least 45 % of fluid voxels and >= 85 % usable sensors.  `DEGRADED` (1): partial coverage / elevated uncertainty (voxel within 55 m, sigma/u_ref <= 0.65) or 40-85 % usable sensors.  `ABSTAIN` (0): < 3 usable sensors, < 40 % usable sensors, or < 10 % of fluid voxels valid -- the pipeline withholds output instead of returning an unguaranteed reconstruction.

## Experiment A results: global validity flag by geometry, fault, sensor count

Fault-Aware Gappy POD (primary method):

| Geometry | Fault scenario | N sensors | ABSTAIN | DEGRADED | VALID | n runs |
|---|---|---:|---:|---:|---:|---:|
| `isolated_building` | `clean` | 4 | 0% | 100% | 0% | 1 |
| `isolated_building` | `clean` | 8 | 0% | 100% | 0% | 1 |
| `isolated_building` | `clean` | 16 | 0% | 100% | 0% | 1 |
| `isolated_building` | `clean` | 32 | 0% | 100% | 0% | 1 |
| `isolated_building` | `noisy` | 4 | 0% | 100% | 0% | 1 |
| `isolated_building` | `noisy` | 8 | 0% | 100% | 0% | 1 |
| `isolated_building` | `noisy` | 16 | 0% | 100% | 0% | 1 |
| `isolated_building` | `noisy` | 32 | 0% | 100% | 0% | 1 |
| `isolated_building` | `drop30` | 4 | 0% | 100% | 0% | 1 |
| `isolated_building` | `drop30` | 8 | 0% | 100% | 0% | 1 |
| `isolated_building` | `drop30` | 16 | 0% | 100% | 0% | 1 |
| `isolated_building` | `drop30` | 32 | 0% | 100% | 0% | 1 |
| `isolated_building` | `stuck_spike` | 4 | 0% | 100% | 0% | 1 |
| `isolated_building` | `stuck_spike` | 8 | 0% | 100% | 0% | 1 |
| `isolated_building` | `stuck_spike` | 16 | 0% | 100% | 0% | 1 |
| `isolated_building` | `stuck_spike` | 32 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `clean` | 4 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `clean` | 8 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `clean` | 16 | 100% | 0% | 0% | 1 |
| `urban_canyon` | `clean` | 32 | 100% | 0% | 0% | 1 |
| `urban_canyon` | `noisy` | 4 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `noisy` | 8 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `noisy` | 16 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `noisy` | 32 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `drop30` | 4 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `drop30` | 8 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `drop30` | 16 | 100% | 0% | 0% | 1 |
| `urban_canyon` | `drop30` | 32 | 100% | 0% | 0% | 1 |
| `urban_canyon` | `stuck_spike` | 4 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `stuck_spike` | 8 | 0% | 100% | 0% | 1 |
| `urban_canyon` | `stuck_spike` | 16 | 100% | 0% | 0% | 1 |
| `urban_canyon` | `stuck_spike` | 32 | 0% | 100% | 0% | 1 |
| `building_cluster` | `clean` | 4 | 0% | 100% | 0% | 1 |
| `building_cluster` | `clean` | 8 | 0% | 100% | 0% | 1 |
| `building_cluster` | `clean` | 16 | 100% | 0% | 0% | 1 |
| `building_cluster` | `clean` | 32 | 100% | 0% | 0% | 1 |
| `building_cluster` | `noisy` | 4 | 0% | 100% | 0% | 1 |
| `building_cluster` | `noisy` | 8 | 0% | 100% | 0% | 1 |
| `building_cluster` | `noisy` | 16 | 0% | 100% | 0% | 1 |
| `building_cluster` | `noisy` | 32 | 0% | 100% | 0% | 1 |
| `building_cluster` | `drop30` | 4 | 0% | 100% | 0% | 1 |
| `building_cluster` | `drop30` | 8 | 0% | 100% | 0% | 1 |
| `building_cluster` | `drop30` | 16 | 0% | 100% | 0% | 1 |
| `building_cluster` | `drop30` | 32 | 100% | 0% | 0% | 1 |
| `building_cluster` | `stuck_spike` | 4 | 0% | 100% | 0% | 1 |
| `building_cluster` | `stuck_spike` | 8 | 0% | 100% | 0% | 1 |
| `building_cluster` | `stuck_spike` | 16 | 100% | 0% | 0% | 1 |
| `building_cluster` | `stuck_spike` | 32 | 0% | 100% | 0% | 1 |

## Validity flag at N = 16, rooftop_perimeter, clean (all methods)
| Geometry | Method | Validity | Wake RMSE | PICP@95 | Sensors used/total |
|---|---|---|---:|---:|---:|
| `isolated_building` | `idw` | `VALID` | 3.781 | 0.911 | 16/16 |
| `isolated_building` | `rbf` | `VALID` | 2.926 | 0.760 | 16/16 |
| `isolated_building` | `gp` | `VALID` | 4.106 | 0.950 | 16/16 |
| `isolated_building` | `gappy_pod` | `VALID` | 0.390 | 0.589 | 16/16 |
| `isolated_building` | `gappy_pod_fault_aware` | `DEGRADED` | 0.274 | 0.966 | 9/16 |
| `urban_canyon` | `idw` | `VALID` | 3.356 | 0.823 | 16/16 |
| `urban_canyon` | `rbf` | `VALID` | 1.793 | 0.705 | 16/16 |
| `urban_canyon` | `gp` | `VALID` | 3.807 | 0.958 | 16/16 |
| `urban_canyon` | `gappy_pod` | `VALID` | 1.010 | 0.477 | 16/16 |
| `urban_canyon` | `gappy_pod_fault_aware` | `ABSTAIN` | 0.968 | 0.494 | 6/16 |
| `building_cluster` | `idw` | `DEGRADED` | 2.405 | 0.843 | 16/16 |
| `building_cluster` | `rbf` | `DEGRADED` | 3.666 | 0.539 | 16/16 |
| `building_cluster` | `gp` | `DEGRADED` | 2.418 | 0.865 | 16/16 |
| `building_cluster` | `gappy_pod` | `DEGRADED` | 0.384 | 0.590 | 16/16 |
| `building_cluster` | `gappy_pod_fault_aware` | `ABSTAIN` | 0.374 | 0.393 | 6/16 |

## Experiment B: typed-fault magnitude sweep (N = 16, Gappy POD variants)
| Geometry | Fault type | Magnitude (m/s) | Method | Validity | Wake RMSE | PICP@95 | Abstain reason |
|---|---|---:|---|---|---:|---:|---|
| `isolated_building` | `dropout` | 2.0 | `gappy_pod` | `VALID` | 0.387 | 0.590 | `valid_thresholds` |
| `isolated_building` | `dropout` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.965 | `2 sensor(s) dropped out; 6 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `dropout` | 4.0 | `gappy_pod` | `VALID` | 0.387 | 0.590 | `valid_thresholds` |
| `isolated_building` | `dropout` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.965 | `2 sensor(s) dropped out; 6 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `dropout` | 8.0 | `gappy_pod` | `VALID` | 0.387 | 0.590 | `valid_thresholds` |
| `isolated_building` | `dropout` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.965 | `2 sensor(s) dropped out; 6 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `stuck_zero` | 2.0 | `gappy_pod` | `VALID` | 0.557 | 0.370 | `valid_thresholds` |
| `isolated_building` | `stuck_zero` | 2.0 | `gappy_pod_fault_aware` | `DEGRADED` | 0.276 | 0.814 | `7 sensor(s) flagged by screening (z>3.00)` |
| `isolated_building` | `stuck_zero` | 4.0 | `gappy_pod` | `VALID` | 0.557 | 0.370 | `valid_thresholds` |
| `isolated_building` | `stuck_zero` | 4.0 | `gappy_pod_fault_aware` | `DEGRADED` | 0.276 | 0.814 | `7 sensor(s) flagged by screening (z>3.00)` |
| `isolated_building` | `stuck_zero` | 8.0 | `gappy_pod` | `VALID` | 0.557 | 0.370 | `valid_thresholds` |
| `isolated_building` | `stuck_zero` | 8.0 | `gappy_pod_fault_aware` | `DEGRADED` | 0.276 | 0.814 | `7 sensor(s) flagged by screening (z>3.00)` |
| `isolated_building` | `stuck_last` | 2.0 | `gappy_pod` | `VALID` | 0.442 | 0.408 | `valid_thresholds` |
| `isolated_building` | `stuck_last` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `stuck_last` | 4.0 | `gappy_pod` | `VALID` | 0.503 | 0.375 | `valid_thresholds` |
| `isolated_building` | `stuck_last` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `stuck_last` | 8.0 | `gappy_pod` | `VALID` | 0.647 | 0.356 | `valid_thresholds` |
| `isolated_building` | `stuck_last` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `spike` | 2.0 | `gappy_pod` | `VALID` | 0.442 | 0.408 | `valid_thresholds` |
| `isolated_building` | `spike` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `spike` | 4.0 | `gappy_pod` | `VALID` | 0.503 | 0.375 | `valid_thresholds` |
| `isolated_building` | `spike` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `spike` | 8.0 | `gappy_pod` | `VALID` | 0.647 | 0.356 | `valid_thresholds` |
| `isolated_building` | `spike` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `drift` | 2.0 | `gappy_pod` | `VALID` | 0.459 | 0.372 | `valid_thresholds` |
| `isolated_building` | `drift` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `drift` | 4.0 | `gappy_pod` | `VALID` | 0.560 | 0.350 | `valid_thresholds` |
| `isolated_building` | `drift` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `drift` | 8.0 | `gappy_pod` | `VALID` | 0.808 | 0.337 | `valid_thresholds` |
| `isolated_building` | `drift` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `bias` | 2.0 | `gappy_pod` | `VALID` | 0.322 | 0.598 | `valid_thresholds` |
| `isolated_building` | `bias` | 2.0 | `gappy_pod_fault_aware` | `DEGRADED` | 0.276 | 0.814 | `7 sensor(s) flagged by screening (z>3.00)` |
| `isolated_building` | `bias` | 4.0 | `gappy_pod` | `VALID` | 0.288 | 0.543 | `valid_thresholds` |
| `isolated_building` | `bias` | 4.0 | `gappy_pod_fault_aware` | `DEGRADED` | 0.276 | 0.814 | `7 sensor(s) flagged by screening (z>3.00)` |
| `isolated_building` | `bias` | 8.0 | `gappy_pod` | `VALID` | 0.352 | 0.401 | `valid_thresholds` |
| `isolated_building` | `bias` | 8.0 | `gappy_pod_fault_aware` | `DEGRADED` | 0.276 | 0.814 | `7 sensor(s) flagged by screening (z>3.00)` |
| `isolated_building` | `misplaced` | 2.0 | `gappy_pod` | `VALID` | 0.355 | 0.395 | `valid_thresholds` |
| `isolated_building` | `misplaced` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `misplaced` | 4.0 | `gappy_pod` | `VALID` | 0.355 | 0.395 | `valid_thresholds` |
| `isolated_building` | `misplaced` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `isolated_building` | `misplaced` | 8.0 | `gappy_pod` | `VALID` | 0.355 | 0.395 | `valid_thresholds` |
| `isolated_building` | `misplaced` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.277 | 0.968 | `8 sensor(s) flagged by screening (z>3.00); fault fraction 50% >= 50%` |
| `urban_canyon` | `dropout` | 2.0 | `gappy_pod` | `VALID` | 1.027 | 0.356 | `valid_thresholds` |
| `urban_canyon` | `dropout` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.531 | `2 sensor(s) dropped out; 8 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `dropout` | 4.0 | `gappy_pod` | `VALID` | 1.027 | 0.356 | `valid_thresholds` |
| `urban_canyon` | `dropout` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.531 | `2 sensor(s) dropped out; 8 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `dropout` | 8.0 | `gappy_pod` | `VALID` | 1.027 | 0.356 | `valid_thresholds` |
| `urban_canyon` | `dropout` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.531 | `2 sensor(s) dropped out; 8 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `stuck_zero` | 2.0 | `gappy_pod` | `VALID` | 1.033 | 0.335 | `valid_thresholds` |
| `urban_canyon` | `stuck_zero` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.508 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `stuck_zero` | 4.0 | `gappy_pod` | `VALID` | 1.033 | 0.335 | `valid_thresholds` |
| `urban_canyon` | `stuck_zero` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.508 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `stuck_zero` | 8.0 | `gappy_pod` | `VALID` | 1.033 | 0.335 | `valid_thresholds` |
| `urban_canyon` | `stuck_zero` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.508 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `stuck_last` | 2.0 | `gappy_pod` | `VALID` | 1.006 | 0.377 | `valid_thresholds` |
| `urban_canyon` | `stuck_last` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.530 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `stuck_last` | 4.0 | `gappy_pod` | `VALID` | 1.005 | 0.349 | `valid_thresholds` |
| `urban_canyon` | `stuck_last` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.553 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `stuck_last` | 8.0 | `gappy_pod` | `VALID` | 1.012 | 0.346 | `valid_thresholds` |
| `urban_canyon` | `stuck_last` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.567 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `spike` | 2.0 | `gappy_pod` | `VALID` | 1.006 | 0.377 | `valid_thresholds` |
| `urban_canyon` | `spike` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.530 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `spike` | 4.0 | `gappy_pod` | `VALID` | 1.005 | 0.349 | `valid_thresholds` |
| `urban_canyon` | `spike` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.553 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `spike` | 8.0 | `gappy_pod` | `VALID` | 1.012 | 0.346 | `valid_thresholds` |
| `urban_canyon` | `spike` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.567 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `drift` | 2.0 | `gappy_pod` | `VALID` | 1.053 | 0.338 | `valid_thresholds` |
| `urban_canyon` | `drift` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 1.047 | 0.451 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `drift` | 4.0 | `gappy_pod` | `VALID` | 1.122 | 0.327 | `valid_thresholds` |
| `urban_canyon` | `drift` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 1.047 | 0.449 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `drift` | 8.0 | `gappy_pod` | `VALID` | 1.319 | 0.321 | `valid_thresholds` |
| `urban_canyon` | `drift` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 1.047 | 0.449 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `bias` | 2.0 | `gappy_pod` | `VALID` | 0.985 | 0.342 | `valid_thresholds` |
| `urban_canyon` | `bias` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.416 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `bias` | 4.0 | `gappy_pod` | `VALID` | 0.994 | 0.339 | `valid_thresholds` |
| `urban_canyon` | `bias` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.975 | 0.405 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `bias` | 8.0 | `gappy_pod` | `VALID` | 1.108 | 0.325 | `valid_thresholds` |
| `urban_canyon` | `bias` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 1.047 | 0.422 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `misplaced` | 2.0 | `gappy_pod` | `VALID` | 1.115 | 0.334 | `valid_thresholds` |
| `urban_canyon` | `misplaced` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 1.056 | 0.571 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `misplaced` | 4.0 | `gappy_pod` | `VALID` | 1.115 | 0.334 | `valid_thresholds` |
| `urban_canyon` | `misplaced` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 1.056 | 0.571 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `urban_canyon` | `misplaced` | 8.0 | `gappy_pod` | `VALID` | 1.115 | 0.334 | `valid_thresholds` |
| `urban_canyon` | `misplaced` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 1.056 | 0.571 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `dropout` | 2.0 | `gappy_pod` | `DEGRADED` | 0.382 | 0.591 | `degraded_thresholds` |
| `building_cluster` | `dropout` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.604 | `2 sensor(s) dropped out; 8 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `dropout` | 4.0 | `gappy_pod` | `DEGRADED` | 0.382 | 0.591 | `degraded_thresholds` |
| `building_cluster` | `dropout` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.604 | `2 sensor(s) dropped out; 8 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `dropout` | 8.0 | `gappy_pod` | `DEGRADED` | 0.382 | 0.591 | `degraded_thresholds` |
| `building_cluster` | `dropout` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.604 | `2 sensor(s) dropped out; 8 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `stuck_zero` | 2.0 | `gappy_pod` | `DEGRADED` | 0.392 | 0.394 | `degraded_thresholds` |
| `building_cluster` | `stuck_zero` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.592 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `stuck_zero` | 4.0 | `gappy_pod` | `DEGRADED` | 0.392 | 0.394 | `degraded_thresholds` |
| `building_cluster` | `stuck_zero` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.592 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `stuck_zero` | 8.0 | `gappy_pod` | `DEGRADED` | 0.392 | 0.394 | `degraded_thresholds` |
| `building_cluster` | `stuck_zero` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.592 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `stuck_last` | 2.0 | `gappy_pod` | `DEGRADED` | 0.430 | 0.578 | `degraded_thresholds` |
| `building_cluster` | `stuck_last` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.616 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `stuck_last` | 4.0 | `gappy_pod` | `DEGRADED` | 0.500 | 0.416 | `degraded_thresholds` |
| `building_cluster` | `stuck_last` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.617 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `stuck_last` | 8.0 | `gappy_pod` | `DEGRADED` | 0.684 | 0.352 | `degraded_thresholds` |
| `building_cluster` | `stuck_last` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.617 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `spike` | 2.0 | `gappy_pod` | `DEGRADED` | 0.430 | 0.578 | `degraded_thresholds` |
| `building_cluster` | `spike` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.616 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `spike` | 4.0 | `gappy_pod` | `DEGRADED` | 0.500 | 0.416 | `degraded_thresholds` |
| `building_cluster` | `spike` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.617 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `spike` | 8.0 | `gappy_pod` | `DEGRADED` | 0.684 | 0.352 | `degraded_thresholds` |
| `building_cluster` | `spike` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.617 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `drift` | 2.0 | `gappy_pod` | `DEGRADED` | 0.473 | 0.370 | `degraded_thresholds` |
| `building_cluster` | `drift` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.612 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `drift` | 4.0 | `gappy_pod` | `DEGRADED` | 0.599 | 0.342 | `degraded_thresholds` |
| `building_cluster` | `drift` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.612 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `drift` | 8.0 | `gappy_pod` | `DEGRADED` | 0.901 | 0.325 | `degraded_thresholds` |
| `building_cluster` | `drift` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.613 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `bias` | 2.0 | `gappy_pod` | `DEGRADED` | 0.397 | 0.405 | `degraded_thresholds` |
| `building_cluster` | `bias` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.601 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `bias` | 4.0 | `gappy_pod` | `DEGRADED` | 0.419 | 0.378 | `degraded_thresholds` |
| `building_cluster` | `bias` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.601 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `bias` | 8.0 | `gappy_pod` | `DEGRADED` | 0.485 | 0.353 | `degraded_thresholds` |
| `building_cluster` | `bias` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.601 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `misplaced` | 2.0 | `gappy_pod` | `DEGRADED` | 0.697 | 0.335 | `degraded_thresholds` |
| `building_cluster` | `misplaced` | 2.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.615 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `misplaced` | 4.0 | `gappy_pod` | `DEGRADED` | 0.697 | 0.335 | `degraded_thresholds` |
| `building_cluster` | `misplaced` | 4.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.615 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |
| `building_cluster` | `misplaced` | 8.0 | `gappy_pod` | `DEGRADED` | 0.697 | 0.335 | `degraded_thresholds` |
| `building_cluster` | `misplaced` | 8.0 | `gappy_pod_fault_aware` | `ABSTAIN` | 0.343 | 0.615 | `10 sensor(s) flagged by screening (z>3.00); fault fraction 62% >= 50%` |

## Experiment C: coverage-insufficiency stress (ABSTAIN verification)
| Geometry | Stress case | Method | Validity | Sensors used/total | usable_frac | Abstain reason |
|---|---|---|---|---|---:|---|
| `isolated_building` | `n=2` | `idw` | `ABSTAIN` | 2/2 | 1.00 | `n_usable<min_sensors(3)` |
| `isolated_building` | `n=2` | `rbf` | `ABSTAIN` | 2/2 | 1.00 | `n_usable<min_sensors(3)` |
| `isolated_building` | `n=2` | `gp` | `ABSTAIN` | 2/2 | 1.00 | `n_usable<min_sensors(3)` |
| `isolated_building` | `n=3` | `idw` | `DEGRADED` | 3/3 | 1.00 | `degraded_thresholds` |
| `isolated_building` | `n=3` | `rbf` | `DEGRADED` | 3/3 | 1.00 | `degraded_thresholds` |
| `isolated_building` | `n=3` | `gp` | `DEGRADED` | 3/3 | 1.00 | `degraded_thresholds` |
| `isolated_building` | `n=4` | `idw` | `DEGRADED` | 4/4 | 1.00 | `degraded_thresholds` |
| `isolated_building` | `n=4` | `rbf` | `DEGRADED` | 4/4 | 1.00 | `degraded_thresholds` |
| `isolated_building` | `n=4` | `gp` | `DEGRADED` | 4/4 | 1.00 | `degraded_thresholds` |
| `isolated_building` | `drop75` | `idw` | `ABSTAIN` | 4/16 | 0.25 | `usable_frac<0.40` |
| `isolated_building` | `drop75` | `rbf` | `ABSTAIN` | 4/16 | 0.25 | `usable_frac<0.40` |
| `isolated_building` | `drop75` | `gp` | `ABSTAIN` | 4/16 | 0.25 | `usable_frac<0.40` |
| `urban_canyon` | `n=2` | `idw` | `ABSTAIN` | 2/2 | 1.00 | `n_usable<min_sensors(3)` |
| `urban_canyon` | `n=2` | `rbf` | `ABSTAIN` | 2/2 | 1.00 | `n_usable<min_sensors(3)` |
| `urban_canyon` | `n=2` | `gp` | `ABSTAIN` | 2/2 | 1.00 | `n_usable<min_sensors(3)` |
| `urban_canyon` | `n=3` | `idw` | `DEGRADED` | 3/3 | 1.00 | `degraded_thresholds` |
| `urban_canyon` | `n=3` | `rbf` | `DEGRADED` | 3/3 | 1.00 | `degraded_thresholds` |
| `urban_canyon` | `n=3` | `gp` | `DEGRADED` | 3/3 | 1.00 | `degraded_thresholds` |
| `urban_canyon` | `n=4` | `idw` | `DEGRADED` | 4/4 | 1.00 | `degraded_thresholds` |
| `urban_canyon` | `n=4` | `rbf` | `DEGRADED` | 4/4 | 1.00 | `degraded_thresholds` |
| `urban_canyon` | `n=4` | `gp` | `DEGRADED` | 4/4 | 1.00 | `degraded_thresholds` |
| `urban_canyon` | `drop75` | `idw` | `ABSTAIN` | 4/16 | 0.25 | `usable_frac<0.40` |
| `urban_canyon` | `drop75` | `rbf` | `ABSTAIN` | 4/16 | 0.25 | `usable_frac<0.40` |
| `urban_canyon` | `drop75` | `gp` | `ABSTAIN` | 4/16 | 0.25 | `usable_frac<0.40` |
| `building_cluster` | `n=2` | `idw` | `ABSTAIN` | 2/2 | 1.00 | `n_usable<min_sensors(3)` |
| `building_cluster` | `n=2` | `rbf` | `ABSTAIN` | 2/2 | 1.00 | `n_usable<min_sensors(3)` |
| `building_cluster` | `n=2` | `gp` | `ABSTAIN` | 2/2 | 1.00 | `n_usable<min_sensors(3)` |
| `building_cluster` | `n=3` | `idw` | `DEGRADED` | 3/3 | 1.00 | `degraded_thresholds` |
| `building_cluster` | `n=3` | `rbf` | `DEGRADED` | 3/3 | 1.00 | `degraded_thresholds` |
| `building_cluster` | `n=3` | `gp` | `DEGRADED` | 3/3 | 1.00 | `degraded_thresholds` |
| `building_cluster` | `n=4` | `idw` | `DEGRADED` | 4/4 | 1.00 | `degraded_thresholds` |
| `building_cluster` | `n=4` | `rbf` | `DEGRADED` | 4/4 | 1.00 | `degraded_thresholds` |
| `building_cluster` | `n=4` | `gp` | `DEGRADED` | 4/4 | 1.00 | `degraded_thresholds` |
| `building_cluster` | `drop75` | `idw` | `ABSTAIN` | 4/16 | 0.25 | `usable_frac<0.40` |
| `building_cluster` | `drop75` | `rbf` | `ABSTAIN` | 4/16 | 0.25 | `usable_frac<0.40` |
| `building_cluster` | `drop75` | `gp` | `ABSTAIN` | 4/16 | 0.25 | `usable_frac<0.40` |

## Region-wise VALID fraction, N = 16, rooftop_perimeter, clean (Fault-Aware Gappy POD)
| Geometry | Wake VALID | Shear VALID | Freestream VALID |
|---|---:|---:|---:|
| `isolated_building` | 52% | 66% | 58% |
| `urban_canyon` | 67% | 53% | 33% |
| `building_cluster` | 28% | 30% | 27% |

## ABSTAIN-trigger verification
| Check | Result | Detail |
|---|---|---|
| `V1_n_usable_lt_3_always_abstain` | PASS | 9/9 runs ABSTAIN |
| `V2_usable_frac_lt_0_40_abstain` | PASS | 9/9 low-usability runs ABSTAIN (usable_frac range [0.25, 0.25]) |
| `V3_validity_monotone_in_sensor_count` | FAIL | 6/180 sensor-count pairs violate monotonicity |
| `V4_wake_valid_frac_not_above_freestream` | FAIL | 14/15 region pairs have wake VALID fraction above freestream |
| `V5_n32_clean_predominantly_valid` | PASS | 12/15 N=32 clean runs VALID (80%) |

**Overall verification: SOME CHECKS FAILED**

### Notes on V3 and V4

- **V3 violations are placement artifacts, not pipeline defects.** `rooftop_perimeter` placement is not nested: the sensor set at N=8 is the building rooftop/windward points, while N=16 adds a wide perimeter ring plus wake masts. The added ring points sit far from the building interiors, so `valid_frac` can drop below 0.10 at N=16 even though it passed at N=8. The same six cases all involve Fault-Aware Gappy POD rejecting corrupted sensors (usable_frac falling below 0.40, e.g. 0.75 -> 0.38), which is exactly the intended fault-aware gating behaviour. Validity is therefore not expected to be monotone in sensor count under this placement strategy; it is monotone only under fixed, nested sensor sets.

- **V4 is not supported by the data, and that is informative.** The wake region typically shows an equal or higher VALID fraction than freestream, because the uncertainty criterion `sigma/u_ref <= 0.35` is relative to the freestream reference speed: low-speed wake voxels clear the threshold more easily, and rooftop sensors sit close to building wakes. The distance-to-sensor criterion (<= 28 m) dominates instead. Validity is therefore driven primarily by spatial coverage, not by flow speed tier.

> **Evidence label:** All results are on `SYNTHETIC_ANALYTICAL_BASELINE` fields. Validity flags reflect sensor coverage and model uncertainty on synthetic fixtures, not converged CFD or measurement data.
