# PHI-FLOW Architecture Specification v1.0

> **Status:** Active foundation contract (`v1.0.0`)  
> **Scope:** `phi-flow-core` headless scientific engine, data schemas, and downstream integration boundaries.  
> **Evidence Discipline:** This specification governs reproducible research artifacts. It does **not** certify any software or model output for flight-critical aviation operations.

---

## 1. Guiding Scientific Thesis & Design Decisions

PHI-FLOW is a **scientific engine first, an engineering platform second, and a public-facing product third**. The software architecture exists to test one central research question:

> *Can a physics-constrained reconstruction operator generalize across unseen urban geometries and realistic sensor-fault patterns — with calibrated, real-time uncertainty bounds — well enough to support a traceable safety argument for UAM operations?*

Four locked architectural decisions govern every module:

1. **The scientific core owns the truth.** Geometry, CFD reference ingestion, virtual sensor generation, reconstruction, uncertainty quantification (UQ), and validation live strictly inside `phi-flow-core`, independent of any web UI, API server, or Setuav Studio plugin.
2. **Every result is traceable.** Every benchmark and reconstruction artifact stores provenance: geometry hash, reference source type, solver settings, boundary conditions, sensor placement, noise/fault seed, method name, package version, and metrics.
3. **Uncertainty and validity are first-class outputs.** No reconstructor returns velocity alone. Every estimate emits `(u_hat, sigma_hat, div_residual, wall_penetration, validity_flag, latency_ms)`.
4. **HPC is an execution target, not a dependency.** Canonical cases and unit benchmarks run on a 16 GB RAM CPU-only workstation; larger multi-fidelity sweeps execute remotely using identical schemas and contracts.

Versioned interfaces make future reuse across API, CesiumJS web portal, and Setuav Studio plugin achievable *by design* (and verified through integration tests rather than assumed).

---

## 2. Three-Layer System Topology

```text
Layer 1: phi-flow-core (Headless Python + OpenFOAM case templates + HDF5/NPZ/Parquet)
    └── Owns: Contracts, Geometry/SDF/STL, Reference Loaders, Virtual Sensors,
              Reconstruction (IDW/RBF/GP/Gappy-POD + future Operators/EnKF),
              UQ & Calibration, Validation Suite, Kinematic Exposure Queries.

Layer 2: phi-flow-api (Implemented via Python stdlib ThreadingHTTPServer; FastAPI planned later)
    └── Wraps Layer 1 over versioned REST endpoints; serves precomputed
        fields and interactive sparse-sensor reconstructions (never mislabelled as live CFD).

Layer 3: External Consumers (Planned Stage 2–3)
    ├── Web Digital Twin (CesiumJS + ENU->WGS84 boundary transform)
    ├── Setuav Studio Plugin (desktop aircraft-exposure integration)
    └── Flight Simulation / Advisory Hazard Analysis (fixed-wing first, then eVTOL)
```

---

## 3. The Six Formal Data Contracts

### 3.1 Contract 1 — Coordinate & Time (`CoordinateFrame`)
| Field | Type | Unit / Convention | Notes |
|---|---|---|---|
| `name` | `str` | Identifier | e.g., `aij_case_a_enu` |
| `frame_type` | `str` | `"ENU"` | Right-handed: `+x` East, `+y` North, `+z` Up |
| `length_unit` | `str` | `"m"` | Strict SI |
| `time_unit` | `str` | `"s"` | Relative to `t0_iso` |
| `origin_lat_deg` | `float` | WGS84 degrees | Used **only** at CesiumJS/geospatial boundary |
| `origin_lon_deg` | `float` | WGS84 degrees | Used **only** at CesiumJS/geospatial boundary |
| `origin_alt_m` | `float` | meters | Altitude datum documented in `altitude_datum` |
| `altitude_datum` | `str` | `"AGL"` / `"MSL"` / `"WGS84_ELLIPSOID"` | Explicit datum prevents height bias |
| `t0_iso` | `str` | ISO-8601 UTC | Reference epoch |

**Boundary Rule:** All CFD domains, solid masks, SDFs, sensor positions, reconstructions, and trajectories operate strictly in local **ENU meters**. Conversion to/from **WGS84** happens solely via `enu_to_wgs84()` / `wgs84_to_enu()` at the visualization/GIS boundary.

### 3.2 Contract 2 — Flow Field (`FlowField`)
| Field | Shape / Type | Unit | Description |
|---|---|---|---|
| `frame` | `CoordinateFrame` | — | Shared coordinate & time frame |
| `x, y, z` | `(nx,), (ny,), (nz,)` | `m` | Monotonic grid coordinates |
| `u, v, w` | `(nx, ny, nz)` or `(nt, nx, ny, nz)` | `m/s` | Velocity components |
| `p` | same shape, optional | `Pa` | Kinematic/static gauge pressure |
| `solid_mask` | `(nx, ny, nz)` bool | — | `True` inside solid buildings (no-slip zone) |
| `sdf` | `(nx, ny, nz)` float, optional | `m` | Signed distance (`<0` solid, `>0` fluid) |
| `timestamps_s` | `(nt,)` float, optional | `s` | Present for unsteady fields |
| `source_type` | `str` | Enum | `SYNTHETIC_ANALYTICAL_BASELINE`, `CFD_RANS`, `CFD_URANS`, `CFD_IDDES`, `CFD_LES`, `WIND_TUNNEL`, `FIELD` |
| `provenance` | `ExperimentProvenance` | JSON | Solver, version, BCs, mesh, refs, notes |

### 3.3 Contract 3 — Sensor & Faults (`SensorNetwork`, `SensorObservation`)
- **Static metadata (`SensorNetwork`):** `sensor_ids`, `positions_enu` `(N, 3)` in `m`, `sensor_types` (`ultrasonic_anemometer`, `pressure_tap`, `pitot_static`, `lidar_los`, `synthetic_probe`), `sampling_rate_hz`, `placement_strategy`, `noise_model`, `reference_case_id`.
- **Dynamic observations (`SensorObservation`):** `values` `(N, 3)` in `m/s` (NaN where missing/dropped), `noise_std` `(N, 3)`, `health_state` per sensor (`OK`, `DROPOUT`, `STUCK`, `SPIKE`, `BIASED`, `DEGRADED`), `timestamp_s`, `is_synthetic: bool` (always `True` for CFD-sampled data).

### 3.4 Contract 4 — Reconstruction (`ReconstructionResult`)
| Field | Type / Shape | Description |
|---|---|---|
| `method_name` | `str` | e.g., `idw`, `rbf`, `gaussian_process`, `gappy_pod` |
| `u_hat, v_hat, w_hat` | `(nx, ny, nz)` `m/s` | Reconstructed 3D velocity components |
| `sigma_u, sigma_v, sigma_w` | `(nx, ny, nz)` `m/s` | Estimated per-component predictive std dev (`>= 0`) |
| `sigma_speed` | `(nx, ny, nz)` `m/s` | Combined speed uncertainty magnitude |
| `div_residual_norm` | `float` | Normalized $\frac{L}{U_{\text{ref}}}\|\nabla \cdot \hat{\mathbf{u}}\|_2$ over interior fluid cells |
| `wall_penetration_mps` | `float` | RMS speed inside `solid_mask` (must be `0.0` after masking) |
| `validity_flag` | `VALID` / `DEGRADED` / `ABSTAIN` | System-level confidence state |
| `validity_map` | `(nx, ny, nz)` uint8 | Per-voxel validity (`2=VALID, 1=DEGRADED, 0=ABSTAIN`) |
| `latency_ms` | `float` | Measured online reconstruction runtime (wall-clock) |
| `notes` | `dict` | Diagnostics, active sensor count, hyperparameters |

### 3.5 Contract 5 — Validation (`ValidationReport`)
Evaluates a `ReconstructionResult` strictly against **withheld fluid points** (never identical to the input sensor locations unless explicitly flagged):
- Global & per-region metrics: `rmse_speed`, `mae_speed`, `nrmse_speed`, `rmse_u/v/w`, `cosine_similarity`.
- Region breakdown: `freestream`, `near_wake_recirculation`, `shear_layer` (preventing low global RMSE from hiding dangerous local errors).
- Physical diagnostics: `div_residual_norm`, `wall_penetration_mps`.
- Uncertainty calibration: `picp_90`, `picp_95`, `mpiw_90`, `mpiw_95`, `gaussian_nll`, `error_sigma_spearman`.
- Runtime & metadata: `latency_ms`, `n_sensors_total`, `n_sensors_ok`, `fault_scenario`, `provenance`.

### 3.6 Contract 6 — API & Exposure Query (Stage 2 Ready)
Planned `FastAPI` endpoints wrap `phi-flow-core` functions directly:
- `GET  /v1/cases` — list registered geometry/CFD cases & provenance.
- `GET  /v1/cases/{case_id}/field` — metadata & slice queries (`z=const`, `y=const`).
- `POST /v1/reconstruct` — submit active sensor subset / fault mask → returns `ReconstructionResult` JSON + `latency_ms`.
- `POST /v1/exposure/trajectory` — submit ENU waypoints `(t, x, y, z, vx, vy, vz)` → returns local wind, `v_rel`, conservative `U_95`, and validity flags.
- `POST /v1/reports` — trigger reproducible benchmark JSON/Markdown report.

*Latency claim rule:* Always report **interactive reconstruction latency** separately from **offline CFD runtime**. Never describe precomputed CFD + live reconstruction as "live CFD".

---

## 4. Target Package Layout

```text
PHI-FLOW/
├── pyproject.toml                  # Installable phi-flow-core package (CPU-first)
├── docs/
│   ├── architecture-spec-v1.md     # This specification (6 frozen contracts)
│   └── ...                         # Research objectives, V&V, governance, roadmap
├── cfd/
│   └── cases/
│       └── aij_isolated_building/  # Reproducible OpenFOAM steady-RANS template
├── src/
│   └── phi_flow/
│       ├── __init__.py
│       ├── contracts.py            # All 6 contracts + ENU<->WGS84 + I/O
│       ├── geometry.py             # Parametric buildings, SDF, watertight STL export
│       ├── reference.py            # Canonical analytical baseline + OpenFOAM loader
│       ├── sensors.py              # Placement (incl. QR pivoting), noise & fault injection
│       ├── reconstruction.py       # IDW, RBF, GP, Gappy-POD + div-free/wall projection
│       ├── validation.py           # Error, physics, calibration metrics & reports
│       └── exposure.py             # Kinematic trajectory wind-exposure queries
├── experiments/
│   └── run_foundation_benchmark.py # Reproducible Foundation Milestone runner
├── results/
│   └── foundation_benchmark/       # Generated report.md, metrics.json, summary plot
└── tests/
    └── test_phi_flow_core.py       # Full unit + contract + integration suite
```

---

## 5. Foundation Milestone Acceptance Criteria

1. `pytest` passes cleanly on a CPU-only Python environment.
2. Parametric geometry exports a valid watertight STL and signed distance field (`sdf`).
3. At least 4 transparent reconstruction methods run on identical sensor layouts, noise models, and fault scenarios against strictly withheld fluid evaluation points.
4. Benchmark reports spatial error breakdown (wake vs freestream), physics residuals, uncertainty calibration (`PICP`, `MPIW`, `NLL`), and wall-clock latency.
5. Synthetic analytical test fields are explicitly labelled `SYNTHETIC_ANALYTICAL_BASELINE`, never confused with CFD or experimental ground truth.
6. An OpenFOAM canonical isolated-building RANS template is included and ready to execute on WSL2/Linux/HPC.
