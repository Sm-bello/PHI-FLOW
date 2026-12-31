# OpenFOAM Transient Case: Gust/Transient Isolated Building

Transient incompressible RANS (pimpleFoam) simulation around an isolated
building with sinusoidal gust modulation and optional wind-direction ramp.
Geometry: same 1:1:2 isolated prism as AIJ Case A (W=10 m, D=10 m, H=20 m).

## Status

Simulation testbed (TRL 4 in simulation). Hardware integration remains
outside this repository — see PHI Lab engineering principles:
physics-grounded modelling, component-specific architecture, reproducibility,
and measured real-time feasibility before any deployment claim.

## Features

| Item | Setting |
|------|---------|
| Solver | `pimpleFoam` (transient PIMPLE-SIMPLE, incompressible) |
| Turbulence | `k-omega SST` RANS (default); switchable to `kOmegaSSTDDES` scale-resolving in `constant/turbulenceProperties` |
| Inlet | Time-varying: `U(t) = Uref * (1 + gustAmplitude * sin(2*pi*gustFreq*time + gustPhase))`, direction `theta(t) = dirTheta0 + dirRampRate * time` |
| Domain | x in [-100, 300] m, y in [-100, 100] m, z in [0, 120] m |
| Mesh | snappyHexMesh around `constant/triSurface/building.stl` + wake-box refinement + prism layers |
| Time stepping | Adjustable time step (`adjustableTimeStep yes`, `maxCo 0.5`, initial `deltaT 0.1 s`) |
| Output | Flow fields every `writeInterval` (5 s); forces on building every 50 steps; wake probes at x/H = 1, 2.5, 5 |

## Gust / direction-ramp control

Edit the `variables` entry of the inlet in `0/U`:

```
variables "Uref=8.0; gustAmplitude=0.30; gustFreq=0.05; gustPhase=0.0; dirTheta0=0.0; dirRampRate=0.0;";
```

- `gustAmplitude=0.30` -> peak-to-mean speed modulation of +/-30%.
- `gustFreq=0.05 Hz` -> 20 s gust period (10 cycles over endTime = 200 s).
- `dirRampRate=0.0` -> fixed wind direction (side `symmetry` patches remain valid).
- Nonzero `dirRampRate` rotates the inlet velocity vector in time. Because the
  side boundaries are `symmetry` patches, a direction ramp is only consistent
  for small ramp angles or after replacing the side patches with suitable
  inlet/outlet (or periodic) conditions — adjust `system/blockMeshDict`
  boundary field accordingly.

The gust mechanism uses swak4Foam `groovyBC` (`libs ("libswak4Foam.so")`),
bundled with ESI OpenFOAM v2212/v2312/v2406.

Plain-OpenFOAM fallback (no swak4Foam): activate the commented
`atmBoundaryLayerInletVelocity` inlet block in `0/U` — steady ABL inflow, no
gust modulation; useful for baseline RANS runs.

## Requirements

- OpenFOAM (ESI v2212 / v2312 / v2406) on WSL2 (Ubuntu-24.04), Linux, or HPC.
- `constant/triSurface/building.stl` — canonical 1:1:2 isolated prism, included
  in this case (generated from `phi_flow.geometry.make_isolated_building()`;
  byte-identical to `cfd/cases/aij_isolated_building/constant/triSurface/building.stl`).

## Running

```bash
cd cfd/cases/gust_transient
chmod +x Allrun Allclean
./Allrun
```

`Allrun` runs blockMesh, surfaceFeatureExtract, snappyHexMesh, checkMesh,
pimpleFoam, then post-processes `forces_building` and `probes_wake` at the
latest time.

```bash
./Allclean   # removes all generated time levels and the mesh
```

## Output for unsteady reconstruction benchmarking

- Time-resolved flow fields at every `writeInterval` (5 s): `0, 5, 10, ...`
  (subject to `purgeWrite 10`, keeping the last 10 time levels).
- `postProcessing/forces_building/0/forces.dat` — time history of force
  coefficients on the building (useful for gust-response vs. steady RANS).
- `postProcessing/probes_wake/` — U and p at wake stations x/H = 1, 2.5, 5.

Each exported time level can be loaded into PHI-FLOW as a `FlowField` with
`timestamp_s` populated via `phi_flow.reference.load_openfoam_sample_csv()`
(per-time-step `sampleDict` CSV export) for unsteady reconstruction
benchmarking.

## Numerical notes

- `system/fvSchemes`: `Euler` time integration (active). Replace with
  `CrankNicholson 0.5` for second-order transient accuracy.
- `system/fvSolution`: PIMPLE with 3 outer correctors; residual control
  1e-4 on p, U, k, omega.
- Residuals should plateau and force histories on the building should become
  cycle-consistent (gust-periodic) before statistics are collected. This case
  template does not itself claim a converged or validated CFD solution — see
  `docs/verification-and-validation.md` and the AIJ Case A convergence plan.

## Reproducibility

- Case files are version-controlled; generated mesh/field output is not
  (see `cfd/README.md`).
- Solver version, turbulence model, mesh resolution, deltaT, and maxCo all
  affect results; record them in any experiment report.
