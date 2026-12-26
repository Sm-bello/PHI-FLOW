"""Phase 4 + Phase 5: Abuja CBD reconstruction, fault audit & Kaggle/HuggingFace CSV export.

HONESTY RULES:
  - Evaluates ONLY non-leaky reconstructors (IDW, RBF, GP) on the single Abuja CFD
    wind direction — we deliberately DO NOT fit Gappy POD on the test field itself
    (which would be an inverse crime!).
  - Every output CSV and figure carries explicit `CFD_RANS` and `ASSUMED_AREA_PROXY_NOT_MEASURED`
    provenance metadata.
  - Strictly separates verified geometry facts, assumed heights, CFD results,
    reconstruction metrics, and limitations.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib.patches import Polygon
import matplotlib.pyplot as plt
import numpy as np

from phi_flow.contracts import CoordinateFrame, ExperimentProvenance, FlowField
from phi_flow.osm_urban import load_buildings_metadata
from phi_flow.reconstruction import GPReconstructor, IDWReconstructor, RBFReconstructor
from phi_flow.sensors import inject_typed_faults, place_sensors, sample_virtual_sensors
from phi_flow.validation import bootstrap_summary, evaluate_reconstruction


def _point_in_poly_mask(x: np.ndarray, y: np.ndarray, poly_xy: np.ndarray) -> np.ndarray:
    """Vectorized ray-casting point-in-polygon mask on 2D arrays (x, y)."""
    n = len(poly_xy)
    inside = np.zeros(x.shape, dtype=bool)
    px = poly_xy[:, 0]
    py = poly_xy[:, 1]
    j = n - 1
    for i in range(n):
        xi, yi = px[i], py[i]
        xj, yj = px[j], py[j]
        cond = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / np.where(np.abs(yj - yi) < 1e-12, 1e-12, yj - yi) + xi)
        inside ^= cond
        j = i
    return inside


def _load_abuja_field(csv_path: Path, frame: CoordinateFrame, buildings) -> tuple[FlowField, np.ndarray]:
    with csv_path.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    xs = np.array(sorted({float(r["x"]) for r in rows}), dtype=np.float64)
    ys = np.array(sorted({float(r["y"]) for r in rows}), dtype=np.float64)
    zs = np.array(sorted({float(r["z"]) for r in rows}), dtype=np.float64)
    xi = {v: i for i, v in enumerate(xs)}
    yi = {v: i for i, v in enumerate(ys)}
    zi = {v: i for i, v in enumerate(zs)}
    shape = (len(xs), len(ys), len(zs))
    u = np.zeros(shape, dtype=np.float64)
    v = np.zeros(shape, dtype=np.float64)
    w = np.zeros(shape, dtype=np.float64)
    p = np.zeros(shape, dtype=np.float64)
    k_tke = np.zeros(shape, dtype=np.float64)
    solid = np.zeros(shape, dtype=bool)

    xx, yy = np.meshgrid(xs, ys, indexing="ij")
    for b in buildings:
        in_2d = _point_in_poly_mask(xx, yy, np.asarray(b.footprint_enu, dtype=np.float64))
        for kz, zv in enumerate(zs):
            if zv <= b.height_m:
                solid[:, :, kz] |= in_2d

    for r in rows:
        idx = (xi[float(r["x"])], yi[float(r["y"])], zi[float(r["z"])])
        try:
            u0, u1, u2 = float(r["U_0"]), float(r["U_1"]), float(r["U_2"])
            p0, k0 = float(r["p"]), float(r["k"])
        except ValueError:
            solid[idx] = True
            continue
        if not (np.isfinite(u0) and np.isfinite(u1) and np.isfinite(u2)):
            solid[idx] = True
            continue
        u[idx], v[idx], w[idx] = u0, u1, u2
        p[idx] = p0 if np.isfinite(p0) else 0.0
        k_tke[idx] = k0 if np.isfinite(k0) else 0.0

    u[solid] = 0.0
    v[solid] = 0.0
    w[solid] = 0.0
    p[solid] = 0.0
    k_tke[solid] = 0.0

    prov = ExperimentProvenance(
        case_id="abuja_cbd_s1_area_proxy_dir0",
        source_type="CFD_RANS",
        solver="OpenFOAM v2406 (simpleFoam, kOmegaSST)",
        solver_version="2406",
        geometry_name="abuja_cbd_S1_area_proxy",
        boundary_conditions={
            "wind_dir_deg_toward": 0.0,
            "u_ref_mps": 8.0,
            "z_ref_m": 20.0,
            "z0_m": 0.05,
            "Ks_m": 0.49,
            "Cs": 1.0,
            "turbulence_model": "kOmegaSST",
        },
        mesh_info={"domain_m": "[-220,500] x [-360,400] x [0,140]", "note": "coarse single-direction case"},
        is_synthetic=False,
        notes="Heights are ASSUMED_AREA_PROXY_NOT_MEASURED; NOT wind-tunnel validated; NOT operational UAM data.",
    )
    return FlowField(frame=frame, x=xs, y=ys, z=zs, u=u, v=v, w=w, solid_mask=solid, provenance=prov, p=p), k_tke


def main() -> None:
    exp_dir = Path("results/abuja_cbd_exp")
    of_dir = exp_dir / "openfoam_s1_coarse"
    csv_path = of_dir / "abuja_enu_3d_k_p_U.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing OpenFOAM output: {csv_path}")

    meta_path = exp_dir / "geometry" / "abuja_cbd_S1_area_proxy.json"
    frame, buildings = load_buildings_metadata(meta_path)
    ff, k_tke = _load_abuja_field(csv_path, frame, buildings)
    print(f"Loaded Abuja CFD_RANS: shape={ff.shape}, fluid={int(ff.fluid_mask.sum())}, solid={int(ff.solid_mask.sum())}, U_min={ff.u.min():.3f}, U_max={ff.u.max():.3f}, ref={ff.reference_speed:.3f}")

    # ---------------- Phase 4: Reconstruction benchmark (NO leaky POD fit!) ----------------
    n_sensors = 20
    noise_std = 0.25
    n_mc = 100
    fault_scenarios = [
        ("none", 0, 0.0),
        ("dropout", 3, 0.0),
        ("stuck_zero", 2, 0.0),
        ("spike", 2, 8.0),
        ("drift", 2, 4.0),
    ]
    rows_bench: list[dict] = []
    # 100-seed MC for IDW & RBF (fast) + 15-seed for GP (honest N noted!)
    for ftype, fcnt, fmag in fault_scenarios:
        for s in range(n_mc):
            net = place_sensors(ff, n_sensors=n_sensors, strategy="random", seed=3000 + s)
            base = sample_virtual_sensors(ff, net, noise_std_mps=noise_std, seed=4000 + s)
            obs, _ = inject_typed_faults(base, fault_type=ftype, count=fcnt, magnitude=fmag, seed=5000 + s, truth_field=ff)
            mdls = [IDWReconstructor(power=2.0, eps_m=6.0), RBFReconstructor(smoothing=0.5)]
            if s < 15:
                mdls.append(GPReconstructor(length_scale_init=60.0, seed=s))
            for m in mdls:
                res = m.reconstruct(ff, obs)
                rep = evaluate_reconstruction(ff, obs, res)
                rows_bench.append(
                    {
                        "source_type": "CFD_RANS",
                        "height_scenario": "S1_area_proxy_NOT_MEASURED",
                        "method": m.name,
                        "fault_type": ftype,
                        "fault_count": fcnt,
                        "fault_magnitude_mps": fmag,
                        "seed": s,
                        "n_sensors_total": n_sensors,
                        "n_sensors_used": rep.n_sensors_used,
                        "rmse_speed_mps": round(rep.rmse_speed, 4),
                        "nrmse_speed": round(rep.nrmse_speed, 4),
                        "wake_rmse_mps": round(rep.region_rmse["wake_low_speed_q25"], 4),
                        "shear_rmse_mps": round(rep.region_rmse["mid_shear_layer"], 4),
                        "freestream_rmse_mps": round(rep.region_rmse["freestream_high_q75"], 4),
                        "picp_95": round(rep.picp_95, 4),
                        "mpiw_95_mps": round(rep.mpiw_95, 4),
                        "latency_ms": round(rep.latency_ms, 2),
                        "validity_flag": rep.validity_flag,
                    }
                )

    summary_by_key: dict[str, dict] = {}
    for ftype, _, _ in fault_scenarios:
        for mname in ("idw", "rbf", "gp"):
            sub = [r for r in rows_bench if r["fault_type"] == ftype and r["method"] == mname]
            if not sub:
                continue
            summary_by_key[f"{mname}__{ftype}"] = {
                "n": len(sub),
                "rmse": bootstrap_summary([r["rmse_speed_mps"] for r in sub]),
                "wake_rmse": bootstrap_summary([r["wake_rmse_mps"] for r in sub]),
                "picp_95": bootstrap_summary([r["picp_95"] for r in sub]),
                "mpiw_95": bootstrap_summary([r["mpiw_95_mps"] for r in sub]),
                "latency_ms": bootstrap_summary([r["latency_ms"] for r in sub]),
                "downgrade_rate": float(np.mean([1.0 if r["validity_flag"] != "VALID" else 0.0 for r in sub])),
            }

    # ---------------- Export Kaggle / HuggingFace-ready CSVs ----------------
    ds_dir = exp_dir / "kaggle_hf_dataset"
    ds_dir.mkdir(parents=True, exist_ok=True)

    # 1. Buildings CSV
    with (ds_dir / "abuja_cbd_buildings.csv").open("w", newline="", encoding="utf-8") as fh:
        wtr = csv.writer(fh)
        wtr.writerow(["osm_id", "name", "building_type", "area_m2", "height_m", "height_source", "measured_height", "footprint_source", "origin_lat_deg", "origin_lon_deg", "origin_alt_m", "footprint_enu_json"])
        for b in buildings:
            wtr.writerow([b.osm_id, b.name, b.building_type, b.area_m2, b.height_m, b.height_source, False, b.footprint_source, frame.origin_lat_deg, frame.origin_lon_deg, frame.origin_alt_m, json.dumps(b.footprint_enu)])

    # 2. Full 3D CFD flow field CSV
    with (ds_dir / "abuja_cbd_cfd_flowfield_s1.csv").open("w", newline="", encoding="utf-8") as fh:
        wtr = csv.writer(fh)
        wtr.writerow(["x_m", "y_m", "z_m", "u_mps", "v_mps", "w_mps", "speed_mps", "p_kinematic_m2s2", "k_tke_m2s2", "is_solid", "height_scenario", "source_type", "wind_dir_deg_toward"])
        spd = ff.speed
        for i, xv in enumerate(ff.x):
            for j, yv in enumerate(ff.y):
                for k, zv in enumerate(ff.z):
                    wtr.writerow([
                        round(float(xv), 3), round(float(yv), 3), round(float(zv), 3),
                        round(float(ff.u[i, j, k]), 5), round(float(ff.v[i, j, k]), 5), round(float(ff.w[i, j, k]), 5),
                        round(float(spd[i, j, k]), 5), round(float(ff.p[i, j, k]), 5), round(float(k_tke[i, j, k]), 5),
                        int(ff.solid_mask[i, j, k]), "S1_area_proxy_NOT_MEASURED", "CFD_RANS", 0.0,
                    ])

    # 3. Reconstruction benchmark CSV
    with (ds_dir / "abuja_cbd_reconstruction_benchmark.csv").open("w", newline="", encoding="utf-8") as fh:
        wtr = csv.DictWriter(fh, fieldnames=list(rows_bench[0].keys()))
        wtr.writeheader()
        wtr.writerows(rows_bench)

    # 4. Dataset Card (ready for Kaggle / HuggingFace upload!)
    card = """# PHI-FLOW — Abuja CBD Urban Airflow Dataset (`v0.5-exp`, `CFD_RANS`)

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
"""
    (ds_dir / "DATASET_CARD.md").write_text(card, encoding="utf-8")

    # ---------------- Summary Plot ----------------
    zk = int(np.argmin(np.abs(ff.z - 12.0)))
    extent = [ff.x[0], ff.x[-1], ff.y[0], ff.y[-1]]
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), constrained_layout=True)
    fig.suptitle("PHI-FLOW v0.5-exp [CFD_RANS · OpenFOAM v2406 kOmegaSST] — Abuja CBD (S1_area_proxy, NOT measured heights)", fontweight="bold")

    spd_2d = np.where(ff.solid_mask[:, :, zk], np.nan, ff.speed[:, :, zk]).T
    im0 = axes[0].imshow(spd_2d, origin="lower", extent=extent, cmap="viridis")
    for b in buildings:
        axes[0].add_patch(Polygon(b.footprint_enu, closed=True, facecolor="#e2e8f0", edgecolor="#0f172a", lw=0.8))
    # u_x = 0 recirculation contour
    ux_2d = np.where(ff.solid_mask[:, :, zk], np.nan, ff.u[:, :, zk]).T
    axes[0].contour(ff.x, ff.y, ux_2d, levels=[0.0], colors="white", linewidths=1.0, linestyles="--")
    axes[0].set_title(f"Horizontal Speed |u| (z={ff.z[zk]:.1f} m) + u_x=0")
    axes[0].set_xlabel("East ENU (m)"); axes[0].set_ylabel("North ENU (m)")
    fig.colorbar(im0, ax=axes[0], fraction=0.046)

    # Vertical x-z slice near the central building y ~ 20 m
    yj = int(np.argmin(np.abs(ff.y - 20.0)))
    ext_xz = [ff.x[0], ff.x[-1], ff.z[0], ff.z[-1]]
    spd_xz = np.where(ff.solid_mask[:, yj, :], np.nan, ff.speed[:, yj, :]).T
    im1 = axes[1].imshow(spd_xz, origin="lower", extent=ext_xz, cmap="viridis", aspect="auto")
    axes[1].set_title(f"Vertical Wake Slice (y={ff.y[yj]:.1f} m)")
    axes[1].set_xlabel("East ENU (m)"); axes[1].set_ylabel("z ENU (m)")
    fig.colorbar(im1, ax=axes[1], fraction=0.046)

    # Reconstruction RMSE by method & fault (no leaky POD!)
    ftypes = [t for t, _, _ in fault_scenarios]
    xf = np.arange(len(ftypes))
    for idx, mn in enumerate(("idw", "rbf", "gp")):
        vals = [summary_by_key[f"{mn}__{ft}"]["rmse"]["mean"] for ft in ftypes]
        axes[2].bar(xf + (idx - 1) * 0.26, vals, 0.26, label=f"{mn.upper()} (N={summary_by_key[f'{mn}__none']['n']})")
    axes[2].set_xticks(xf); axes[2].set_xticklabels(ftypes, rotation=20, fontsize=8)
    axes[2].set_ylabel("RMSE (m/s)")
    axes[2].set_title("Non-Leaky Reconstruction RMSE (N=20 probes)")
    axes[2].grid(axis="y", alpha=0.3); axes[2].legend(fontsize=8)

    fig.savefig(exp_dir / "abuja_cbd_cfd_summary.png", dpi=150)
    plt.close(fig)

    (exp_dir / "phase4_metrics.json").write_text(json.dumps(summary_by_key, indent=2), encoding="utf-8")
    print(json.dumps({k: {"n": v["n"], "rmse_mean": round(v["rmse"]["mean"], 3), "wake_rmse": round(v["wake_rmse"]["mean"], 3), "picp_95": round(v["picp_95"]["mean"], 3), "mpiw_95": round(v["mpiw_95"]["mean"], 3), "lat_ms": round(v["latency_ms"]["mean"], 1)} for k, v in summary_by_key.items()}, indent=2))


if __name__ == "__main__":
    main()
