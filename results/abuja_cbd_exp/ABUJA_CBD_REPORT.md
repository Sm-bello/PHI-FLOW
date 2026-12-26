# PHI-FLOW `v0.5-exp` — Abuja CBD First Real-City CFD Experiment Report

> **Branch:** `exp/abuja-cbd-v0.5` (branched off tagged `v0.4.0`; `v0.4.0` and `main` untouched).  
> **Data-source label:** `CFD_RANS` — OpenFOAM v2406 `simpleFoam` (`kOmegaSST`, coarse single-direction case).  
> **Status:** Preliminary, single-direction, assumed-height urban district simulation — **NOT** validated against measurements, **NOT** city-wide, **NOT** operational UAM readiness.

---

## 1. Verified Geometry Facts (Phase 1 — Geometry QA)

- **ENU origin:** `9.055° N, 7.490° E, 476.0 m AGL` (right-handed ENU meters, ground plane `z = 0`).
- **Existing `v0.4.0` STL (`geometry/abuja_cbd/abuja_cbd.stl`) `surfaceCheck`:**
  - `140` triangles, `84` vertices, `0` illegal triangles, `0` duplicate nearby points.
  - Closed manifold (`"Surface is closed. All edges connected to two faces."`), `7` unconnected parts.
  - Bounding box: `(-69.554, -225.888, 0)` to `(343.294, 255.676, 10.5) m`.
  - **Defects detected:**
    1. Triangle quality min = `0.00759` (sliver edge `1.88 m` beside `202.8 m` facade).
    2. `surfaceCheck` flagged `"More than one normal orientation"` across the 7 disconnected parts.
    3. **2 of 7 buildings extend outside the nominal `[-220, +220] m` (`440 × 440 m`) patch:** `osm=607655632` (`23,614.7 m²`, reaches `x=343.3 m, y=255.7 m`) and `osm=779744262` (`131.8 m²`, reaches `y=-225.9 m`).
- **OSM Extraction Completeness Audit (ways + multipolygon relations inside `440 × 440 m`):**
  - `7` `way["building"]` elements (all 7 exported).
  - **`2` missing `relation["building"]` multipolygons discovered** (not yet extruded by `v0.4.0`'s ways-only query):
    - `relation 10811249` — *ZENITH Bank Abuja* (`building=house`, `roof:shape=flat`, `type=multipolygon`)
    - `relation 10813577` (`building=yes`, `roof:shape=gabled`, `type=multipolygon`)
  - **`0 / 9` (`0%`)** of all building objects carry an OSM `height` or `building:levels` tag.

| OSM ID | Area (m²) | Vertices | BBox x (m) | BBox y (m) | Outside ±220 m? |
|---|---:|---:|---|---|---|
| `607655632` | `23,614.7` | 6 | `[142.1, 343.3]` | `[11.5, 255.7]` | **Yes** |
| `302294835` | `4,554.8` | 4 | `[-69.6, 21.7]` | `[-27.5, 70.6]` | No |
| `299304524` | `997.3` | 10 | `[25.4, 70.0]` | `[-105.1, -63.5]` | No |
| `779744908` | `424.0` | 10 | `[60.9, 90.7]` | `[-211.6, -183.6]` | No |
| `779744262` | `131.8` | 4 | `[119.0, 135.0]` | `[-225.9, -206.3]` | **Yes** |
| `779744263` | `80.6` | 4 | `[103.5, 116.0]` | `[-162.2, -149.9]` | No |
| `779744264` | `46.6` | 4 | `[77.4, 86.8]` | `[-176.8, -167.5]` | No |

---

## 2. Assumed / Imputed Building Heights (Phase 2)

Available remote height products investigated (not downloaded into this offline repo yet):
- **Google Open Buildings 2.5D Temporal** (`GOOGLE/Research/open-buildings-temporal/v1`, annual 2016–2023, `0.5 m` raster / `~4 m` effective Sentinel-2 resolution, GEE/COG export).
- **Microsoft Global ML Building Footprints** (ODbL, includes ML height estimates on select regions; `-1` when unavailable; accessible via Planetary Computer / GitHub CSV links).

Three **explicitly assumed, non-measured** scenarios were generated (`results/abuja_cbd_exp/geometry/`):
- `S0_uniform_10_5m` (`ASSUMED_UNIFORM_DEFAULT`): all 7 buildings = `10.5 m`.
- **`S1_area_proxy` (`ASSUMED_AREA_PROXY_NOT_MEASURED`, used in Phase 3 CFD):** `[11.2, 22.6, 28.0, 8.4, 8.3, 8.1, 9.4] m` (`max_h = 28.0 m`).
- `S2_tall_core` (`ASSUMED_SENSITIVITY_SCENARIO_NOT_MEASURED`): `[16.0, 25.0, 35.0, 10.5, 10.5, 10.5, 10.5] m`.

---

## 3. Coarse CFD Numerical Results (Phase 3 — OpenFOAM v2406 `kOmegaSST`)

- **Setup:** domain `[-220, 500] × [-360, 400] × [0, 140] m`; `kOmegaSST` + `libatmosphericModels.so`; Richards–Hoxey ABL (`Uref = 8.0 m/s` at `Zref = 20 m`, `z0 = 0.05 m`, `d = 0.0`, `Ks = 0.49 m`, `Cs = 1.0`); `wind_dir = 0° (+x East)`; stage 1 `upwind` (120 iters) → stage 2 `linearUpwind` (ran to iter `450`, **`sampleCloud` exported from saved checkpoint `time = 330`** due to `writeInterval 330`).
- **Mesh:** **`130,309` cells** — **`Failed 1 mesh check`**: `Max skewness = 6.03488` (`4` highly skew faces near sliver triangle edge).
- **Stability & residuals:** **`TRAILING_BOUNDING = 0`** (even with `kOmegaSST`!). At iter `450`: `Ux_init = 7.20e-4`, `Uy_init = 5.08e-3`, `Uz_init = 5.42e-3`, `p_init = 1.56e-2`, `k_init = 4.53e-3`, `omega_init = 5.05e-4`, global continuity `-1.58e-8` (cumulative `-1.92e-6`). **Not yet converged to `1e-4`!**
- **Wall `y+`:** ground `min 1,814 / max 116,613 / avg 45,428`; `abuja_cbd` `min 3,324 / max 171,105 / avg 38,414` (very high-`y+` rough wall-function regime).
- **Exported 3D ENU grid (`abuja_enu_3d_k_p_U.csv`):** `(25, 25, 12) = 7,500` points (`7,125` fluid, `375` solid masked), `U_min = -3.170 m/s`, `U_max = 10.733 m/s`, `U_ref(p95) = 10.180 m/s`.

---

## 4. Non-Leaky Sparse Reconstruction Results (Phase 4)

Because only **1 wind direction** was run for Abuja CBD, **Gappy POD was deliberately NOT fit on the test field** (avoiding the inverse crime). Only non-leaky interpolators (`IDW`, `RBF`, `GP`) were evaluated on `N = 20` random probes (`σ = 0.25 m/s`; `100` seeds for IDW/RBF, `15` seeds for GP).

| Method | Fault Scenario | N | RMSE (m/s) | Wake RMSE (m/s) | PICP@95 | MPIW@95 (m/s) | Latency mean (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
| `idw` | `none` | 100 | 2.865 | 4.601 | 0.939 | 4.962 | 65.3 |
| `rbf` | `none` | 100 | **2.547** | **3.389** | 0.844 | 3.064 | **22.7** |
| `gp` | `none` | 15 | 2.848 | 4.806 | 0.914 | 4.499 | 802.0 |
| `idw` | `dropout (3)` | 100 | 2.909 | 4.632 | 0.936 | 4.943 | 57.3 |
| `rbf` | `dropout (3)` | 100 | 2.677 | 3.529 | 0.831 | 3.077 | 21.5 |
| `gp` | `dropout (3)` | 15 | 2.884 | 4.808 | 0.908 | 4.532 | 701.5 |
| `idw` | `stuck_zero (2)` | 100 | 3.094 | 4.094 | 0.950 | 5.938 | 67.8 |
| `rbf` | `stuck_zero (2)` | 100 | 3.645 | 3.962 | 0.817 | 3.491 | 23.0 |
| `gp` | `stuck_zero (2)` | 15 | 3.044 | 4.220 | 0.921 | 5.452 | 835.6 |
| `idw` | `spike (2, 8 m/s)` | 100 | 3.090 | 4.732 | 0.961 | 7.276 | 63.7 |
| `rbf` | `spike (2, 8 m/s)` | 100 | 3.736 | 4.335 | 0.796 | 4.250 | 22.5 |
| `gp` | `spike (2, 8 m/s)` | 15 | 3.060 | 4.904 | 0.939 | 6.837 | 813.3 |
| `idw` | `drift (2, 4 m/s)` | 100 | 2.941 | 4.920 | 0.944 | 5.534 | 60.7 |
| `rbf` | `drift (2, 4 m/s)` | 100 | 2.920 | 3.803 | 0.812 | 3.346 | 21.8 |
| `gp` | `drift (2, 4 m/s)` | 15 | 2.954 | 5.132 | 0.913 | 5.051 | 759.7 |

*(Notice the harsh reality: `N = 20` probes across a `480 × 540 × 55 m` real multi-building wake yields **`2.55–3.74 m/s` RMSE**, and RBF jumps `+1.19 m/s` under 2 spike faults with `PICP@95 = 0.796`.)*

---

## 5. City-Wide Simulation Feasibility & Honest UAM Operational Readiness

- **Why city-wide OpenFOAM was NOT run on this workstation:** Abuja's urban footprint spans tens of `km²` with tens of thousands of buildings. At `~1–2 m` wake resolution, a single city-wide steady RANS mesh requires **tens to hundreds of millions of cells** (`>100 GB RAM` and HPC nodes — far beyond a 16 GB laptop sharing 8 cores with `reactingFoam`). A district-scale `440 × 440 m` patch (`130k` cells) took ~20 min serial at `nice -n 19`.
- **Honest UAM operational readiness: `TRL 2–3 (Research Prototype Only)`** — **NOT** operationally ready for UAM flight operations, vertiport dispatch, or flight-critical control:
  - `0%` measured building heights in this patch.
  - `2` missing multipolygon buildings (`ZENITH Bank Abuja` + 1 gabled structure).
  - `1` failed `checkMesh` skewness check (`max = 6.03`) and residuals not yet at `1e-4`.
  - No wind-tunnel / field-anemometer validation yet.
  - No temporal gust/turbulence or rotor-wake coupling yet.

---

## 6. Community Dataset Package (Kaggle / Hugging Face Ready)

Located in `results/abuja_cbd_exp/kaggle_hf_dataset/`:
- `abuja_cbd_buildings.csv` (`1.8 KB`) — 7 building polygons, ENU bboxes, areas, assumed heights, provenance.
- `abuja_cbd_cfd_flowfield_s1.csv` (`804 KB`) — 7,500 3D ENU grid rows (`u, v, w, speed, p, k, is_solid`).
- `abuja_cbd_reconstruction_benchmark.csv` (`135 KB`) — 1,075 benchmark rows (`IDW`, `RBF`, `GP` × 5 fault scenarios).
- `DATASET_CARD.md` (`1.7 KB`) — licenses (`MIT` + `ODbL 1.0`), schema, and explicit caveat warnings.

## 7. Limitations & Failed Checks Summary
- `checkMesh`: failed 1 check (`Max skewness = 6.03488`, 4 faces).
- `simpleFoam`: stopped at `450` before reaching `1e-4` (`p_init = 1.56e-2`); exported CSV is from `time = 330` (writeInterval modulo).
- Geometry QA: `2` OSM multipolygon relations missed by `v0.4.0`'s ways-only extractor; `2` buildings cross nominal `±220 m` patch boundary; `0/9` OSM objects have height metadata.
- First Overpass check script hit a Python quote syntax error; fixed cleanly in `experiments/abuja_phase1_qa.py`.
- Initial `run_abuja_coarse.sh` wrapper was interrupted by a server restart; resumed cleanly from checkpoint `120` via `resume_abuja_stage2.sh`.
