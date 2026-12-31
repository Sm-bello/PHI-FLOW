# PHI-FLOW — CFD vs Wind-Tunnel Validation Report Template

**Project:** PHI-FLOW — Fault-Aware Sparse Reconstruction of Urban Wind Fields with Regional Uncertainty Calibration  
**Lab:** Physics Hybrid Integrity Lab (PHI Lab), Nigeria  
**Template target:** `results/validation_report_template.md` — one filled copy per validated case, e.g. `results/aij_case_a_validation/report.md`  
**Evidence status:** All numeric entries below are **placeholders** (`[TBD]`, `<example>`). A report may only be labelled `CFD_RANS_VALIDATED` after the real numbers are entered and every acceptance criterion passes. Until then the case remains `CFD_RANS_UNCONVERGED` / `CFD_RANS_UNVALIDATED`.

---

## 1. Purpose and scope

This template documents the comparison of PHI-FLOW OpenFOAM RANS predictions against the AIJ Case A isolated-building wind-tunnel experiment (Meng & Hibi 1998; measurement practice per Tominaga et al. 2008). It follows the project's Verification and Validation Plan (`docs/verification-and-validation.md`):

- **Verification** (code/mesh/solver correctness) is a prerequisite and is recorded separately (residual histories, mesh-quality logs, GCI study).
- **Validation** (agreement with physical measurement) is recorded here.

**In scope:** surface pressure coefficients on the building faces and wake velocity profiles at x/H = 2, 5, 10 for the AIJ Case A isolated prism under neutral ABL inflow.

**Out of scope:** reconstruction-method benchmarking, Abuja CBD field data, unsteady/gust cases, certification for aviation or UAM operations.

**Integrity rule:** synthetic `SYNTHETIC_ANALYTICAL_BASELINE` results are never reported here as experimental validation. Report only what was actually measured or computed; mark anything proposed but not yet executed as `[PROPOSED]`.

---

## 2. Report identity and provenance

| Field | Entry (fill in) |
|---|---|
| Report ID / Experiment ID | `FLOW-VAL-001` (or next free ID from `experiments/README.md`) |
| Case ID | `aij_case_a_isolated_building` |
| CFD case directory | `cfd/cases/aij_isolated_building` |
| Report date | `<YYYY-MM-DD>` |
| Report author | `<name, PHI Lab>` |
| Reviewed by | `<name, independent of code author>` |
| PHI-FLOW version / commit | `v0.5.0-prep`, `<git SHA>` |
| OpenFOAM version | `ESI v2212 / v2312 / v2406` (state exact) |
| Geometry source | `phi_flow.geometry.make_isolated_building(W=10 m, D=10 m, H=20 m)` → `constant/triSurface/building.stl` |
| Mesh version / ID | `<mesh label, e.g. medium-wl1>`; total cell count `<N>` |
| Solver | `simpleFoam`, steady-state, incompressible |
| Turbulence closure | `kOmegaSST` |
| Experimental reference | AIJ Case A isolated building — Meng & Hibi (1998); practice: Tominaga et al. (2008) |
| Reynolds number (target) | `Re = U·H/ν = <value>` at `<U_ref> m/s`, `<H> m`, `<ν> m²/s` |
| Inflow condition | Neutral ABL, Richards–Hoxey equilibrium profile |
| Output label candidate | `CFD_RANS_UNCONVERGED` → `CFD_RANS_VALIDATED` (decision in Section 9) |

---

## 3. CFD setup

### 3.1 Geometry
Isolated rectangular prism, `W × D × H = 10 m × 10 m × 20 m` (1:1:2), centred at `(0, 0, 10)`, wind direction `0°` (flow along +x). ENU coordinates.

### 3.2 Computational domain
| Boundary | Location | Condition |
|---|---|---|
| Inlet | `x = -100 m` (5H upwind) | Richards–Hoxey neutral ABL, `U_ref = <8.0> m/s` at `Z_ref = <20> m`, `z0 = <0.5> m` |
| Outlet | `x = +300 m` (15H downwind) | zero-gradient `U`, fixed `p = 0` |
| Sides / top | `y = ±100 m`, `z = 120 m` | `symmetryPlane` |
| Ground | `z = 0` | `noSlip`, rough wall function (`nutkAtmRoughWallFunction`) |
| Building walls | all building patches | `noSlip`, `kqRWallFunction` / `omegaWallFunction` |

### 3.3 Mesh
- Base mesh: `<Nx × Ny × Nz>` cells → approx. `<total>` cells after snappy refinement
- Building surface refinement: level `<(3 4)>`
- Wake-box refinement: level `<2>`
- Boundary layers: `<5>` layers on building, expansion `<1.3>`; `<3>` layers on ground
- Max non-orthogonality: `<50>` deg
- `y+` target: `<30–100>` for wall-function resolution (state measured range)

Attach: `checkMesh` log (`results/<case>/log.checkMesh`) and mesh-quality summary (min orthogonal quality, max aspect ratio, skewness).

### 3.4 Solver settings (`system/fvSolution`, `system/fvSchemes`)
- Solver: `simpleFoam`, `endTime <1000>`, `writeInterval <50>`
- Pressure: `GAMG`, tolerance `1e-07`, `relTol 0.01`, `nPre/nPost/nFinestSweeps 2`
- `(U|k|omega)`: `smoothSolver`, `symGaussSeidel`, tolerance `1e-07`, `relTol 0.05`
- `nNonOrthogonalCorrectors: 2`; `pRefCell 0`, `pRefValue 0`
- Relaxation: `p 0.3`, `U 0.6`, `k 0.4`, `omega 0.4`
- Schemes: `div(phi,k)` / `div(phi,omega)` = `linearUpwind`; `grad(p) cellLimited Gauss linear 1`; state remaining schemes verbatim from `system/fvSchemes`

### 3.5 Convergence criteria (all must hold before validation)
| Criterion | Target | Evidence |
|---|---|---|
| `p` initial residual | ≤ `1e-4` | `simpleFoam.log` residualControl |
| `U` initial residual | ≤ `1e-4` | `simpleFoam.log` |
| `k`, `omega` initial residual | ≤ `1e-4` | `simpleFoam.log` |
| Force coefficient `Cd` plateau | `ΔCd < 1%` over 100 iterations | `forces_building` function object |
| Probe-drift history | saved and stable | `probes_wake` + post-processing |
| Trailing bounding messages | `0` | solver log tail |

Attach residual plot and `Cd`/`Cl` history plot.

---

## 4. Experimental data source (AIJ Case A)

| Item | Entry |
|---|---|
| Reference | Meng & Hibi (1998), AIJ Case A isolated building wind-tunnel test |
| Best-practice context | Tominaga et al. (2008), AIJ guidelines for CFD validation of wind environment |
| Model scale | `<scale, e.g. 1:100>`; model height `<H_m> m` |
| Wind-tunnel | `<facility, section size>` |
| Approach flow | neutral ABL simulation; `<spire/fence/roughness>` description |
| Mean reference speed | `U_ref = <value> m/s` at height `z = <value> m` (state height explicitly) |
| Turbulence intensity | `I_u = <%>` at building height (state measurement height) |
| Power-law / log-law exponent | `<alpha>` or `<z0>` of the tunnel ABL profile |
| Reynolds number (experiment) | `Re = U·H/ν = <value>` |
| Reynolds number (CFD) | `Re = U·H/ν = <value>`; state mismatch and similarity assumption if not matched |
| Quantities measured | Surface pressure coefficients `Cp` (windward, leeward, sides, roof); wake velocity profiles `U/U_ref` at x/H = 2, 5, 10 |
| Pressure taps | `<number>` taps per face; tap locations `<list or reference to figure>` |
| Wake measurement | `<probe type, e.g. Pitot / hot-wire>` at heights `<z/H values>` |
| Data file(s) | `<path(s), e.g. data/aij_case_a/surface_pressure.csv>` |
| Measurement uncertainty (exp.) | `<± value>` — see Section 8 |
| Data provenance | `<published table / digitized from figure / supplied by authors>`; digitization method and uncertainty if digitized |

**Note:** PHI-FLOW does not possess AIJ Case A experimental measurements. Before filling Section 4, obtain the dataset (Meng & Hibi 1998 / AIJ database) and record its provenance explicitly. Do not substitute the analytical baseline or synthetic CFD fields for experimental data.

---

## 5. Comparison methodology

### 5.1 Quantity definitions

Surface pressure coefficient:
```
Cp = (p_surface - p_ref) / (0.5 * rho * U_ref^2)
```
where `p_ref` and `U_ref` are the experiment's stated reference pressure and speed (state both). CFD `Cp` is computed at the same wall locations/taps as the experiment by sampling the converged `p` field onto the building surface patches.

Wake velocity profile at station `x/H = s`:
```
U_norm(z) = U_x(x = s·H, y = 0, z) / U_ref(z)
```
normalized by the local approach-flow speed at height `z` (state whether experiment normalizes by hub/building-height speed instead).

### 5.2 Error metrics

For a set of `N` matched CFD–experiment pairs `(c_i^Cfd, c_i^Exp)`:

| Metric | Formula | Units / notes |
|---|---|---|
| Mean signed error (bias) | `(1/N) Σ (c^Cfd − c^Exp)` | Cp or `U/U_ref` |
| Mean absolute error | `(1/N) Σ \|c^Cfd − c^Exp\|` | Cp or `U/U_ref` |
| RMSE | `sqrt((1/N) Σ (c^Cfd − c^Exp)^2)` | Cp or `U/U_ref` |
| NRMSE | `RMSE / (c_max − c_exp)` or `/ U_ref` | state normalization |
| Max absolute error | `max_i \|c^Cfd − c^Exp\|` | Cp or `U/U_ref` |
| Pearson r | correlation of matched pairs | dimensionless |
| Scatter index | `RMSE / mean(c^Exp)` | % |
| Wake profile error (station s) | `RMSE_s / range(U_norm)` at x/H = s | %, criterion in Section 7 |

Compute metrics **per face** for surface pressure (windward, leeward, side A, side B, roof) and **per wake station** (x/H = 2, 5, 10). Do not aggregate faces into a single number without also reporting the per-face table — wake and separation errors must not be hidden by freestream agreement.

### 5.3 Interpolation / sampling rules
- CFD values sampled at exact experimental tap coordinates; if taps lie between cell centres, use nearest face-centre value with interpolation method stated (state method and max interpolation distance).
- Wake profiles compared at the same `z/H` levels as the experiment; interpolate CFD linearly in `z` only if experiment levels differ from CFD probe levels, and state it.
- Points inside the building volume and within `<1 cell>` of the wall are excluded from wake metrics.

---

## 6. Results (placeholder tables — replace with real values)

### 6.1 Surface pressure coefficients (Cp)

| Location / tap | `Cp_exp` | `Cp_cfd` | Error (cfd − exp) | `\|Error\|` | Within exp. uncertainty? |
|---|---|---|---|---|---|
| Windward face peak (stagnation) | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Windward face, z/H = 0.25 | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Windward face, z/H = 0.50 | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Windward face, z/H = 0.75 | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Leeward face centre | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Side face A, windward edge | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Side face A, leeward edge | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Side face B, windward edge | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Side face B, leeward edge | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Roof, leading edge | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Roof, centre | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Roof, trailing edge | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |

**Per-face summary**

| Face | Mean signed error | MAE | RMSE | Max | \|error\| | N taps | Pass (|err| < 0.1)? |
|---|---|---|---|---|---|---|---|
| Windward | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Leeward | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Side A | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Side B | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| Roof | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |

Attach: Cp scatter plot (CFD vs experiment), Cp distribution plots per face, surface pressure contour image of the case.

### 6.2 Wake velocity profiles

| Station | Height z/H | `U_norm_exp` | `U_norm_cfd` | Error | Within uncertainty? |
|---|---|---|---|---|---|
| x/H = 2 | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| ... (repeat for every measured level) | | | | | |
| x/H = 5 | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| x/H = 10 | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |

**Per-station summary**

| Station | RMSE (m/s or norm) | NRMSE | Max error | Profile error < 15% at x/H=5? | Pass? |
|---|---|---|---|---|---|
| x/H = 2 | `[TBD]` | `[TBD]` | `[TBD]` | n/a | `[TBD]` |
| x/H = 5 | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` |
| x/H = 10 | `[TBD]` | `[TBD]` | `[TBD]` | n/a | `[TBD]` |

Attach: overlay plot of experiment vs CFD `U_norm(z)` at each station, with uncertainty bands (Section 8).

---

## 7. Acceptance criteria

All criteria must be met for the `CFD_RANS_VALIDATED` label. Failure in any row keeps the label `CFD_RANS_UNCONVERGED`/`CFD_RANS_UNVALIDATED` and blocks downstream benchmark publication.

| # | Criterion | Threshold | Measured | Pass/Fail | Evidence |
|---|------|---|---|---|---|
| A1 | Pressure residual `p_init` | ≤ `1e-4` | `[TBD]` | `[TBD]` | residual log |
| A2 | Velocity/turbulence residuals | ≤ `1e-4` | `[TBD]` | `[TBD]` | residual log |
| A3 | `Cd` plateau | `ΔCd < 1%` over 100 iters | `[TBD]` | `[TBD]` | `forces_building` plot |
| A4 | Windward-face Cp error | `< 0.1` (mean absolute) | `[TBD]` | `[TBD]` | Section 6.1 |
| A5 | Wake profile error at x/H = 5 | `< 15%` (NRMSE of `U_norm`) | `[TBD]` | `[TBD]` | Section 6.2 |
| A6 | Grid independence | GCI < 5% on wake `min U_x` and surface `Cp` | `[TBD]` | `[TBD]` | `experiments/analyze_gci.py` output |
| A7 | Reynolds-number similarity | `|Re_cfd − Re_exp| / Re_exp` stated; `< 20%` or similarity justified | `[TBD]` | `[TBD]` | Sections 2 & 4 |
| A8 | Uncertainty overlap | majority of matched pairs within combined (exp. + CFD) uncertainty bounds | `[TBD]` | `[TBD]` | Section 8 |

Thresholds A4/A5 are adopted from `cfd/cases/aij_isolated_building/CONVERGENCE_PLAN.md` and may be tightened for a specific campaign; any change must be recorded here with justification before the run.

---

## 8. Uncertainty bounds

Report three uncertainty contributions and their combination. All entries `[TBD]` until measured/computed.

### 8.1 Experimental measurement uncertainty
| Source | Standard uncertainty `u` | Distribution | Coverage `k` | Expanded `U = k·u` | Basis |
|---|---|---|---|---|---|
| Pressure transducer / tap | `[TBD] Cp` | normal | 2 | `[TBD] Cp` | calibration certificate |
| Velocity probe (Pitot/hot-wire) | `[TBD] m/s` | normal | 2 | `[TBD] m/s` | calibration certificate |
| Tap / probe positioning | `[TBD] m` | uniform | `√3` | `[TBD] m` | model tolerance |
| Reference speed `U_ref` | `[TBD] m/s` | normal | 2 | `[TBD] m/s` | tunnel calibration |
| Blockage / tunnel interference | `[TBD] %` | — | — | `[TBD] %` | AIJ best-practice estimate |

Expanded experimental uncertainty on `Cp`: `U_exp,Cp = [TBD] Cp` (k = 2, approx. 95% coverage).

### 8.2 CFD discretization and modelling uncertainty
| Source | Estimate | Method | Evidence |
|---|---|---|---|
| Discretization (GCI), wake `min U_x` | `[TBD] %` | Richardson extrapolation, 3 meshes (Celik et al. 2008) | `experiments/analyze_gci.py` |
| Discretization (GCI), surface `Cp` | `[TBD] %` | Richardson extrapolation, 3 meshes | `experiments/analyze_gci.py` |
| Iteration / convergence tolerance | `[TBD]` | residual plateau + probe drift | residual log |
| Turbulence-model form (kOmegaSST vs experiment) | `[TBD]` | model-sensitivity run (state if not done) | — |
| Inflow ABL profile mismatch | `[TBD]` | sensitivity to `z0`, `U_ref` | — |
| Combined CFD expanded uncertainty `U_cfd` | `[TBD] Cp` / `[TBD] %` | root-sum-square of above, k = 2 | — |

### 8.3 Combined uncertainty and overlap check
Combined expanded uncertainty for each matched pair:
```
U_comb = sqrt(U_exp^2 + U_cfd^2)
```
A pair is **consistent** if `|c^Cfd − c^Exp| ≤ U_comb`.

Report:
- Fraction of surface-pressure pairs consistent: `[TBD] %` (target: majority; all windward-face taps should pass).
- Fraction of wake-profile points consistent at x/H = 5: `[TBD] %` (target: majority).
- Combined uncertainty on windward peak `Cp`: `±[TBD]`.

If agreement falls outside combined uncertainty for a systematic region (e.g. roof suction), report it as a limitation in Section 10 — do not adjust the experiment to fit the CFD.

---

## 9. Label decision

Complete only after Sections 3–8 are filled with real data.

| Decision gate | Result |
|---|---|
| All verification convergence criteria (A1–A3) passed? | `[YES / NO]` |
| Grid independence (A6) demonstrated? | `[YES / NO]` |
| All acceptance criteria (A4, A5, A7, A8) passed? | `[YES / NO]` |
| Experimental data provenance documented (Section 4)? | `[YES / NO]` |
| Uncertainty bounds quantified (Section 8)? | `[TBD]` |

**Final label:**
- `CFD_RANS_VALIDATED` — only if every gate above is `YES` and the independent reviewer signs Section 10.
- `CFD_RANS_UNCONVERGED` — convergence not achieved.
- `CFD_RANS_UNVALIDATED` — converged but not yet compared to experiment, or comparison failed.

Label: `[TBD]`  
Signed (code author): `<name, date>`  
Signed (independent reviewer): `<name, date>`  

---

## 10. Limitations and research-integrity statement

1. This report covers **one geometry** (AIJ Case A isolated prism, 1:1:2), one wind direction (`0°`), one inflow (neutral ABL), and one turbulence closure (`kOmegaSST`). It does **not** validate building clusters, urban canyons, gust/transient flow, or the Abuja CBD case.
2. A numerical match to wind-tunnel data is validation **for this defined purpose only**; it is not certification for aviation safety, UAM control, or operational wind warnings.
3. All entries marked `[TBD]` are pending real measurement/CFD data. No synthetic or analytical value has been substituted for experimental data.
4. Disagreement with experiment, if found, is reported as-is (Section 6) with uncertainty bounds (Section 8); no result was adjusted, selected, or suppressed to improve agreement.
5. The reconstruction methods in `src/phi_flow` remain evaluated on `SYNTHETIC_ANALYTICAL_BASELINE` (`src/phi_flow/validation.py`) and are **not** validated by this report.

### References
- Meng, J. & Hibi, K. (1998). AIJ Case A — isolated building wind-tunnel pressure/wake measurements. Architectural Institute of Japan.
- Tominaga, Y. et al. (2008). AIJ guidelines for practical applications of CFD to pedestrian wind environment around buildings. *Journal of Wind Engineering and Industrial Aerodynamics*, 96(10–11), 1749–1761.
- Celik, I. B. et al. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *Journal of Fluids Engineering*, 130(7).
- PHI-FLOW docs: `docs/verification-and-validation.md`, `cfd/cases/aij_isolated_building/CONVERGENCE_PLAN.md`, `results/README.md`, `experiments/README.md`.

---

### How to use this template
1. Copy to `results/aij_case_a_validation/report.md` (or per-campaign directory).
2. Run the AIJ case to convergence per `CONVERGENCE_PLAN.md`; archive logs and plots into the results directory.
3. Obtain AIJ Case A measurements; store under `data/aij_case_a/` with provenance.
4. Compare using `experiments/compare_openfoam_windtunnel.py` (or equivalent); fill Sections 6–8.
5. Complete the Section 9 gates; obtain independent review signature; set the label.
