# OpenFOAM Canonical Case: Building Cluster (4-Building High-Rise Cluster)

Steady incompressible RANS neutral ABL simulation around a building cluster
(4 buildings, varying heights 12-32 m, interference wakes).
Geometry generated from `phi_flow.geometry.make_building_cluster` → STL export.

## Requirements
- OpenFOAM (ESI v2212 / v2312 / v2406) on WSL2 (`Ubuntu-24.04`), Linux, or HPC.
- Watertight STL generated from `phi_flow-core`:
  ```python
  from phi_flow.geometry import make_building_cluster
  geom = make_building_cluster()
  geom.export_stl("cfd/cases/building_cluster/constant/triSurface/buildings.stl")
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
- Building interference wakes (wake-wake interaction between clustered buildings)
- Channeling effects between closely spaced buildings
- Complex recirculation zones in building gaps
- Convergence target: residuals ≤ 1e-4, force coefficients plateau, GCI < 5% on wake velocity
