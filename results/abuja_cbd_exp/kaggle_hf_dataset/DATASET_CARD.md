# PHI-FLOW — Abuja CBD Urban Airflow Dataset (`v0.5-exp`, `CFD_RANS`)

> **WARNING / DATA-PROVENANCE NOTICE**
> - **Footprints:** OpenStreetMap (© OpenStreetMap contributors, ODbL 1.0). Only the 7 `way["building"]` polygons ≥ 25 m² are included; 2 OSM `multipolygon` relations (`10811249` ZENITH Bank Abuja, `10813577`) were discovered during QA and are NOT yet extruded in this export.
> - **Heights:** **0/9** OSM objects in the patch had `height` or `building:levels` tags. Heights in `S1_area_proxy` (`8.1–28.0 m`) are **assumed area-scaled proxies**, **NOT measured observations**.
> - **CFD:** Coarse single-direction OpenFOAM v2406 steady-RANS (`kOmegaSST`, `Uref = 8.0 m/s` at `Zref = 20 m`, `z0 = 0.05 m`, `Ks = 0.49 m`, `Cs = 1.0`). **Not** wind-tunnel validated; **not** city-wide; **not** suitable for operational UAM flight control or safety decisions.

## Files
1. `abuja_cbd_buildings.csv` — 7 Abuja CBD building polygons in local ENU meters (`origin: 9.055°N, 7.490°E, 476 m AGL`), area, assumed height, and explicit provenance tags.
2. `abuja_cbd_cfd_flowfield_s1.csv` — 7,500 regular 3D ENU grid samples (`25 × 25 × 12`, `[-110, 370] × [-250, 290] × [2, 57] m`): `u, v, w, speed, p, k, is_solid`.
3. `abuja_cbd_reconstruction_benchmark.csv` — Non-leaky sparse-sensor reconstruction trials (`IDW`, `RBF`, `GP`; 100 seeds for IDW/RBF, 15 seeds for GP) across 5 fault scenarios (`none`, `dropout`, `stuck_zero`, `spike`, `drift`).

## Licences
- Code & derived CFD/benchmark tables: **MIT License** (PHI Lab, `https://github.com/Sm-bello/PHI-FLOW`).
- Building footprint geometry: **ODbL 1.0** (OpenStreetMap contributors).
