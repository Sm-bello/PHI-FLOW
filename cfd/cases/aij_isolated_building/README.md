# OpenFOAM Canonical Case: AIJ-Style Isolated Building (1:1:2 Prism)

This template implements a steady incompressible RANS neutral atmospheric boundary layer (ABL)
simulation around an isolated rectangular building (`W = 10 m`, `D = 10 m`, `H = 20 m`) following
COST 732 / AIJ best-practice domain sizing.

## Requirements
- OpenFOAM (ESI v2212 / v2312 / v2406) on WSL2 (`Ubuntu-24.04`), Linux, or HPC.
- Watertight STL generated from `phi-flow-core`:
  ```python
  from phi_flow.geometry import make_isolated_building
  make_isolated_building(height_m=20.0, width_m=10.0).export_stl(
      "cfd/cases/aij_isolated_building/constant/triSurface/building.stl"
  )
  ```

## Domain & Boundary Conditions (ENU meters)
- Domain: `x in [-100, 300] m` (5H upwind, 15H downwind), `y in [-100, 100] m` (5H each side), `z in [0, 120] m` (6H height).
- Inflow (`inlet`, `-x`): Richards–Hoxey equilibrium neutral ABL (`Uref = 8.0 m/s` at `Zref = 20 m`, `z0 = 0.5 m`).
- Outlet (`outlet`, `+x`): zero-gradient velocity, fixed `p = 0`.
- Sides & top: `symmetryPlane`.
- Ground & building walls: `noSlip` with rough/smooth wall functions (`kqRWallFunction`, `omegaWallFunction`, `nutkAtmRoughWallFunction`).
- Solver: `simpleFoam` with `kOmegaSST` turbulence closure.

## Running
```bash
chmod +x Allrun Allclean
./Allrun
```
On a 16 GB RAM CPU workstation, keep `blockMesh` + `snappyHexMesh` cell count between `0.5M` and `1.5M` cells.
