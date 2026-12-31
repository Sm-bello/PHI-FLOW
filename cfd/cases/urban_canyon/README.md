# OpenFOAM Canonical Case: Urban Canyon (2-Building Street Canyon)

Steady incompressible RANS neutral ABL simulation around an urban street canyon
configuration (2 parallel buildings, W = 10 m, D = 10 m, H = 20 m each, canyon
spacing = 2H = 40 m). Geometry generated from `phi_flow.geometry.make_urban_canyon`
→ watertight STL export. A third infill building can be added to the geometry for
a 3-building canyon variant.

## Requirements
- OpenFOAM (ESI v2212 / v2312 / v2406) on WSL2 (`Ubuntu-24.04`), Linux, or HPC.
- `phi-flow-core` installed (importable `phi_flow.geometry`), or pre-generate the STL.
- `Allrun` regenerates `constant/triSurface/buildings.stl` automatically from
  `make_urban_canyon` when it is missing; equivalently:
  ```python
  from phi_flow.geometry import make_urban_canyon
  make_urban_canyon(
      height_m=20.0,
      width_m=10.0,
      length_m=10.0,
      canyon_gap_m=40.0,  # canyon spacing = 2H
  ).export_stl("cfd/cases/urban_canyon/constant/triSurface/buildings.stl")
  ```

## Domain & Boundary Conditions (ENU meters)
- Domain: `x in [-100, 300] m`, `y in [-100, 100] m`, `z in [0, 120] m`
- Inflow (`inlet`, `-x`): Richards–Hoxey equilibrium neutral ABL (`Uref = 8.0 m/s` at `Zref = 20 m`, `z0 = 0.5 m`)
- Outlet (`outlet`, `+x`): zero-gradient velocity, fixed `p = 0`
- Sides & top: `symmetryPlane`
- Ground & building walls: `noSlip` with wall functions
- Solver: `simpleFoam` with `kOmegaSST` turbulence closure

## Running
```bash
chmod +x Allrun Allclean
./Allrun
```

## Expected Flow Features
- Street-canyon vortex (primary recirculation between buildings)
- Roof-level shear layer
- Downstream wake interference between buildings
- Convergence target: residuals ≤ 1e-4, Cd plateau, GCI < 5% on canyon vortex intensity
