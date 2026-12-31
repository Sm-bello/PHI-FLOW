# AIJ Case A — Experimental Data Specification & OpenFOAM Match Parameters

**Task:** `aij-case-a-spec`
**Case:** `cfd/cases/aij_isolated_building` (isolated rectangular prism, W × D × H = 10 × 10 × 20 m, 1:1:2)
**Project:** PHI-FLOW — Physics Hybrid Integrity Lab (PHI Lab), Nigeria
**Status:** Proposed specification. No experimental data has been ingested yet.

## 1. Purpose and scope

This specification defines (a) the AIJ Case A isolated-building wind-tunnel experimental data PHI-FLOW must acquire to validate its CFD, and (b) the OpenFOAM run parameters to configure so the simulation matches the experiment.

It is a pre-validation specification: it states **what data is needed** and **what to run**, not validation results. All `[TBD]` entries must be filled from Meng & Hibi (1998) and/or Tominaga et al. (2008) before any validation claim is made. Synthetic `SYNTHETIC_ANALYTICAL_BASELINE` values are never substituted for experiment here.

**In scope:** surface pressure coefficients on the building faces and wake velocity profiles at x/H = 2, 5, 10 for the AIJ Case A isolated prism under neutral ABL inflow.

**Out of scope:** reconstruction-method benchmarking, Abuja CBD field data, unsteady/gust cases, aviation/UAM certification.

## 2. Experiment identity

| Item | Specification |
|---|---|
| Reference | AIJ Case A isolated building — Meng & Hibi (1998); measurement practice per Tominaga et al. (2008) best-practice guidelines |
| Geometry | Rectangular prism, W × D × H = 10 × 10 × 20 m (1:1:2), centred at (0, 0, 10) m |
| Wind direction | 0° (flow normal to the windward face, along +x). ENU coordinates. |
| Terrain / inflow | Neutral atmospheric boundary layer, flat terrain, roughness z0 = 0.5 m |
| Reference velocity | U_ref = 8.0 m/s at Z_ref = 20 m (= H) |
| Air kinematic viscosity | ν = 1.5 × 10⁻⁵ m²/s |
| Reynolds number | Re_H = U_ref · H / ν = 8.0 × 20 / 1.5×10⁻⁵ ≈ 1.07 × 10⁷ (full-scale equivalent at U_ref = 8.0 m/s) |
| Flow regime | Steady, incompressible, neutral ABL; modelled with RANS kOmegaSST (simpleFoam) |

## 3. Experimental data required

Cp is defined as Cp = (p_surface − p_ref) / (0.5 · ρ · U_ref²), referenced to the same reference pressure/height as the experiment.

### 3.1 Surface pressure coefficients (Cp)

| Building face | Quantity needed | Tap locations / notes | Source status |
|---|---|---|---|
| Windward (x = −5 m) | Peak Cp and distribution | peak near centre at z/H ≈ 0.5–0.7; full pressure-tap grid | `[TBD]` — Meng & Hibi (1998) |
| Leeward (x = +5 m) | Suction (negative Cp) distribution | wake recirculation region | `[TBD]` — Meng & Hibi (1998) |
| Side faces (y = ±5 m) | Cp distribution | spanwise variation | `[TBD]` — Meng & Hibi (1998) |
| Roof (z = +20 m) | Cp distribution | suction peaks near leading edge / corners | `[TBD]` — Meng & Hibi (1998) |

### 3.2 Wake velocity profiles

Mean streamwise velocity U_x normalised by U_ref, on the wake centreline (y = 0) at z/H = 0.5 (z = 10 m), downstream of the building:

| Station | x (m) | x/H | Quantity needed | Source status |
|---|---|---|---|---|
| Wake 1 | 40 | 2 | U_x/U_ref profile vs z; centreline min U_x | `[TBD]` |
| Wake 2 | 100 | 5 | U_x/U_ref profile vs z | `[TBD]` |
| Wake 3 | 200 | 10 | U_x/U_ref profile vs z | `[TBD]` |

Also required: wake centreline minimum U_x (peak velocity deficit / reverse flow) at each station.

### 3.3 Reynolds number and inflow turbulence

| Quantity | Value / source |
|---|---|
| Target Re_H = U_ref · H / ν | `[TBD]` — experiment value at model scale; CFD target ≈ 1.07 × 10⁷ full-scale equivalent |
| Approach turbulence intensity I_u at Z_ref | `[TBD]` — neutral ABL wind tunnel, typically ~1–3% |
| Integral length scale of approach turbulence | `[TBD]` |

### 3.4 Measurement uncertainty

Record the expanded (k = 2) or standard uncertainty for every measured quantity, so CFD error can be assessed against measurement uncertainty rather than against zero:

- Surface pressure transducer accuracy / Cp uncertainty — `[TBD]`
- Pressure-tap location uncertainty — `[TBD]`
- Wake velocity (hot-wire / PIV) uncertainty — `[TBD]`
- Reference velocity U_ref uncertainty — `[TBD]`
- Blockage and model-alignment uncertainty — `[TBD]`

## 4. OpenFOAM run parameters to match the experiment

### 4.1 Solver and physics

- Solver: `simpleFoam` (steady-state, incompressible RANS)
- Turbulence closure: `kOmegaSST` (RAS), `turbulence on`
- Transport model: `Newtonian`, ν = 1.5 × 10⁻⁵ m²/s (`constant/transportProperties`)
- Reference density: ρ = 1.225 kg/m³
- Time control: `endTime 1000`, `writeInterval 50`, `purgeWrite 4`, `maxIter 5000` (`system/controlDict`)

### 4.2 Domain and boundary conditions (ENU, metres)

| Patch | Location | Condition |
|---|---|---|
| inlet | x = −100 m (5H upwind) | Richards–Hoxey equilibrium neutral ABL; U_ref = 8.0 m/s at Z_ref = 20 m; z0 = 0.5 m; d = 0; zGround = 0 (`atmBoundaryLayerInletVelocity/K/Omega`) |
| outlet | x = +300 m (15H downwind) | `inletOutlet` U (inletValue 0), fixed p = 0 |
| sides | y = ±100 m (5H each side) | `symmetry` |
| top | z = 120 m (6H) | `symmetryPlane` |
| ground | z = 0 | `noSlip`, `nutkAtmRoughWallFunction`, `kqRWallFunction`, `omegaWallFunction` |
| building walls | all building patches | `noSlip`, `kqRWallFunction` / `omegaWallFunction` |

### 4.3 Mesh (`system/blockMeshDict`, `system/snappyHexMeshDict`)

- Base blockMesh: (200 × 100 × 60) cells, `simpleGrading (1 1 2.5)` over x[−100,300], y[−100,100], z[0,120]
- snappyHexMesh: `addLayers true`; building surface refinement level (3 4), patch type `wall`; wake box (−25 −25 0) to (90 25 45) at level 2
- Boundary layers: 5 layers on `building.*` (expansion 1.3); 3 layers on `ground` (expansion 1.2)
- Mesh quality: `maxNonOrtho 50`, `maxBoundarySkewness 20`
- Target y+: 30–100 for wall-function resolution (verify with `checkMesh` / `yPlusRAS`)
- Cell count: keep between 0.5M and 1.5M on a 16 GB workstation

### 4.4 Numerics (`system/fvSolution`, `system/fvSchemes`)

- Pressure: GAMG, tolerance 1e-07, relTol 0.01, nPre/nPost/nFinestSweeps 2
- (U\|k\|omega): smoothSolver / symGaussSeidel, tolerance 1e-07, relTol 0.05
- Final solvers: `pFinal` / `(U|k|omega)Final` with relTol 0
- SIMPLE: nNonOrthogonalCorrectors 2, consistent yes, pRefCell 0, pRefValue 0
- residualControl: p ≤ 1e-4, U ≤ 1e-4, (k\|omega) ≤ 1e-4
- Relaxation: p 0.3, U 0.6, k 0.4, omega 0.4
- Schemes: grad(U) cellLimited Gauss linear 1; grad(p) cellLimited Gauss linear 1; div(phi,U/k/omega) bounded Gauss linearUpwind; laplacian Gauss linear corrected; interpolation linear; snGrad corrected

### 4.5 Initial fields (`0/`)

- U: uniform (8 0 0) m/s; inlet via `atmBoundaryLayerInletVelocity` (Uref 8.0, Zref 20.0, z0 0.5)
- k: uniform 0.85 m²/s²; inlet `atmBoundaryLayerInletK`
- omega: uniform 0.25 1/s; inlet `atmBoundaryLayerInletOmega`
- p: uniform 0; fixed 0 at outlet

### 4.6 Function objects (outputs for comparison)

- `forces_building`: patches `(building)`, rhoInf 1.225, CofR (0 0 10) → Cd/Cl history
- `probes_wake`: U and p at centreline (y = 0, z = 10 m = z/H 0.5)

Current probes: x = 5, 10, 20, 50, 100 m → x/H = 0.25, 0.5, 1, 2.5, 5.
Required for AIJ Case A validation: x/H = 2, 5, 10 → x = 40, 100, 200 m.

**Required change to `system/controlDict`:** add probe points `(40 0 10)` [x/H = 2] and `(200 0 10)` [x/H = 10] to `probes_wake`; keep `(100 0 10)` [x/H = 5].

## 5. Acceptance criteria (before relabelling `CFD_RANS_VALIDATED`)

All of the following must hold (per `CONVERGENCE_PLAN.md`):

1. **Grid independence:** GCI < 5% on wake U_x min and surface Cp (3-mesh Richardson extrapolation, Celik 2008).
2. **Solver convergence:** p, U, k, omega initial residuals ≤ 1e-4 **and** force coefficient Cd plateau (ΔCd < 1% over 100 iterations).
3. **Experimental comparison:**
   - Cp error < 0.1 on the windward face.
   - Wake profile error < 15% at x/H = 5.
4. **Reynolds number:** matched to experiment / Re-independence argued for the bluff body.

Only after 1–4 pass may outputs be relabelled `CFD_RANS_UNCONVERGED` → `CFD_RANS_VALIDATED`. Until then the case remains `CFD_RANS_UNCONVERGED` / `CFD_RANS_UNVALIDATED`.

## 6. Integrity and traceability

- Distinguish **Simulated** (this OpenFOAM case) from **Experimentally validated** (only after Section 5 passes against real wind-tunnel data). Do not claim wind-tunnel or hardware validation from simulation alone.
- Do not fabricate experimental values. Every `[TBD]` entry must be sourced from Meng & Hibi (1998) and/or Tominaga et al. (2008), with the source recorded.
- `SYNTHETIC_ANALYTICAL_BASELINE` results are never reported as experimental validation.
