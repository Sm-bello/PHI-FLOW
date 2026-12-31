# CFD Convergence Plan — AIJ Isolated Building

## Status
- **Before:** All 7 quadrant directions labelled `CFD_RANS_UNCONVERGED`; none reached residual ≤ 1e-4 on `p_init`.
- **After:** Convergence targets defined below; configuration updated to achieve them.

## Convergence Criteria (all must be met)

| Criterion | Target | Measurement |
|---|---|---|
| p residual | ≤ 1e-4 | SIMPLE residualControl |
| U residual | ≤ 1e-4 | SIMPLE residualControl |
| k, omega residual | ≤ 1e-4 | SIMPLE residualControl |
| Force coefficient (Cd) plateau | ΔCd < 1% over 100 iterations | `forces_building` function object |
| Wake velocity min (U_x) | Grid-independent (GCI < 5%) | 3-mesh Richardson extrapolation |
| Surface pressure (Cp) | Grid-independent (GCI < 5%) | 3-mesh Richardson extrapolation |

## Configuration Changes Made

### system/fvSolution
- `p` solver tolerance: 1e-06 → 1e-07, relTol: 0.05 → 0.01, added nPreSweeps/nPostSweeps/nFinestSweeps
- `(U|k|omega)` solver tolerance: 1e-06 → 1e-07, relTol: 0.1 → 0.05
- Added `pFinal`/`(U|k|omega)Final` solver dictionaries with relTol 0
- `nNonOrthogonalCorrectors`: 1 → 2 (critical for sharp building corners)
- Added `pRefCell 0`, `pRefValue 0` (incompressible pressure reference)
- Added `maxIter 5000`
- Pressure relaxation: 0.3 (was implicit default)
- U/k/omega relaxation: 0.7/0.5/0.5 → 0.6/0.4/0.4 (more conservative for separated flow)

### system/fvSchemes
- `div(phi,k)` and `div(phi,omega)`: upwind → linearUpwind (less numerical diffusion)
- Added `grad(p) cellLimited Gauss linear 1`
- Added turbulence production/dissipation laplacian schemes
- Added `pRefCell 0`, `pRefValue 0`

### system/blockMeshDict
- Base mesh: (100 50 30) → (200 100 60) — 4× base resolution

### system/snappyHexMeshDict
- `addLayers`: false → true (boundary layer mesh for wall functions)
- Building surface refinement: level (2 3) → (3 4)
- Wake box refinement: level 1 → level 2
- Added boundary layer configuration for `building.*` (5 layers, expansion 1.3) and `ground` (3 layers)
- Building patch type: wall (for noSlip + wall functions)
- `maxNonOrtho`: 65 → 50

### system/controlDict
- `writeInterval`: 200 → 50 (more frequent convergence monitoring)
- `purgeWrite`: 2 → 4
- Added `forces_building` function object (Cd/Cl monitoring — more reliable than residuals alone)
- Added `probes_wake` function object (wake velocity at x/H = 0.25, 0.5, 1, 2.5, 5)

## Running the Case

```bash
cd cfd/cases/aij_isolated_building
chmod +x Allrun Allclean
./Allrun
```

Monitor convergence:
```bash
# Residuals
tail -f simpleFoam.log | grep -E "^Time|Solving for"

# Force coefficients (plateau indicates convergence)
postProcess -func forces_building -latestTime

# Wake profiles
postProcess -func probes_wake -latestTime
```

## 3-Mesh Grid Independence Study

Three meshes must be run to establish grid independence per CElik (2008):

| Mesh | Base cells | Building levels | Wake levels | Target cells |
|---|---|---|---|---|
| 3A (coarse) | 200×100×60 | (3 4) | 2 | ~0.5M |
| 3B (medium) | 300×150×90 | (4 5) | 3 | ~1.0M |
| 3C (fine) | 400×200×120 | (4 5) | 3 | ~1.5M |

For each mesh:
1. Run simpleFoam until residuals ≤ 1e-4 AND Cd plateaus
2. Extract wake centerline profile at z/H = 0.5
3. Extract surface pressure coefficients on building faces
4. Compute GCI using `experiments/analyze_gci.py`

**Target:** GCI < 5% on wake U_x min and surface pressure Cp before any reconstruction benchmark is published.

## Experimental Validation Path

Once grid independence is achieved (GCI < 5%), validate against AIJ Case A isolated building wind-tunnel data. The required experimental data and the matching OpenFOAM run parameters are specified in [`AIJ_CASE_A_SPEC.md`](AIJ_CASE_A_SPEC.md):

- **Reference:** Meng & Hibi (1998), Tominaga et al. (2008) best-practice guidelines
- **Comparison:** Surface pressure coefficients (windward peak, leeward suction, side faces, roof) + wake velocity profiles at x/H = 2, 5, 10
- **Reynolds number:** Re = U·H/ν matched to experiment
- **Acceptance:** Cp error < 0.1 on windward face, wake profile error < 15% at x/H = 5

Only after passing both grid independence and experimental validation can outputs be relabelled from `CFD_RANS_UNCONVERGED` → `CFD_RANS_VALIDATED`.