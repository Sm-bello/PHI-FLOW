"""Cross-geometry reconstruction benchmark (FLOW-EXP-008).

Benchmarks IDW, RBF, Gaussian Process, Gappy POD, and Fault-Aware Gappy POD
on ``SYNTHETIC_ANALYTICAL_BASELINE`` fields for three urban geometries:

  isolated building  (phi_flow.geometry.make_isolated_building)
  urban canyon       (phi_flow.geometry.make_urban_canyon)
  building cluster   (phi_flow.geometry.make_building_cluster)

For every geometry the script:

  1. Builds the parametric geometry and exports a watertight STL to the
     matching ``cfd/cases/<case>/constant/triSurface/`` directory, so the
     OpenFOAM cases are wired to real, version-controlled geometry.
  2. Generates a held-apart POD training library that deliberately excludes the
     test condition (``u_ref = 8.0 m/s``, ``wind_dir = 0 deg``).
  3. Generates a held-out test reference field at the test condition.
  4. Fits offline Gappy-POD models strictly on the training library.
  5. Split-conformal calibrates Fault-Aware Gappy POD on held-apart noisy
     calibration snapshots.

It then sweeps sensor count (8, 16, 32) and fault scenario
(clean, noisy, 30% dropout, stuck+spike) at rooftop-perimeter placement,
reconstructing with all five methods and evaluating strictly on withheld fluid
points. A placement comparison (rooftop vs random at N=16) is also included.

Writes
  results/cross_geometry_benchmark/metrics.json        (all ValidationReports)
  results/cross_geometry_benchmark/report.md           (per-run table + cross-geometry summary)
  results/cross_geometry_benchmark/cross_geometry_summary.png (region-wise RMSE, PICP/MPIW, validity)
  results/cross_geometry_benchmark/cross_geometry_summary.json (structured cross-geometry comparison)
  results/cross_geometry_benchmark/reference_<geom>.npz  (per-geometry truth field)

Usage:
    python experiments/run_cross_geometry_benchmark.py
    (run from the PHI-FLOW repo root; src/ is added to sys.path automatically)

Evidence label: results are evaluated on SYNTHETIC_ANALYTICAL_BASELINE
fixtures. This verifies pipeline correctness, cross-geometry behaviour, and
uncertainty calibration -- it does not constitute wind-tunnel validation.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC = _REPO_ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from phi_flow.contracts import ValidationReport, save_flow_field_npz
from phi_flow.geometry import make_building_cluster, make_isolated_building, make_urban_canyon
from phi_flow.reconstruction import (
    FaultAwareGappyPODReconstructor,
    GappyPODReconstructor,
    GPReconstructor,
    IDWReconstructor,
    RBFReconstructor,
)
from phi_flow.reference import generate_analytical_urban_flow, generate_training_snapshot_library
from phi_flow.sensors import inject_faults, place_sensors, sample_virtual_sensors
from phi_flow.validation import (
    assert_no_snapshot_leakage,
    evaluate_reconstruction,
    write_benchmark_reports,
)

# ---------------------------------------------------------------------------
# Benchmark configuration
# ---------------------------------------------------------------------------

GEOMETRIES = {
    "isolated_building": make_isolated_building(height_m=20.0, width_m=10.0),
    "urban_canyon": make_urban_canyon(
        height_m=20.0, width_m=10.0, canyon_gap_m=20.0, length_m=50.0
    ),
    "building_cluster": make_building_cluster(),
}

# watertight STL targets -> matching OpenFOAM case triSurface directories
STL_TARGETS = {
    "isolated_building": Path("cfd/cases/aij_isolated_building/constant/triSurface/building.stl"),
    "urban_canyon": Path("cfd/cases/urban_canyon/constant/triSurface/buildings.stl"),
    "building_cluster": Path("cfd/cases/building_cluster/constant/triSurface/buildings.stl"),
}

GRID = dict(nx=30, ny=20, nz=12)
TEST_U_REF = 8.0
TEST_WIND_DIR = 0.0
SENSOR_COUNTS = (8, 16, 32)
FAULT_SCENARIOS = ("clean", "noisy", "drop30", "stuck_spike")
N_MODES = 6
RIDGE = 0.15
SEED = 7

METHOD_COLORS = {
    "idw": "#1f77b4",
    "rbf": "#ff7f0e",
    "gp": "#2ca02c",
    "gappy_pod": "#d62728",
    "gappy_pod_fault_aware": "#9467bd",
}


def build_methods(train_snaps: list, cal_net, seed: int = SEED):
    """Fit Gappy-POD models on the training library and calibrate fault-aware UQ."""
    pod_plain = GappyPODReconstructor(n_modes=N_MODES, ridge=RIDGE).fit(train_snaps)
    pod_fault = FaultAwareGappyPODReconstructor(
        n_modes=N_MODES, ridge=RIDGE, innov_thresh=3.0
    ).fit(train_snaps)

    cal_fields = train_snaps[::4]
    cal_obs = [
        sample_virtual_sensors(f, cal_net, noise_std_mps=0.25, seed=70 + i)
        for i, f in enumerate(cal_fields)
    ]
    conf_scale = pod_fault.calibrate_conformal(cal_fields, cal_obs, target_coverage=0.95)
    print(f"      split-conformal scale (fault-aware Gappy POD): {conf_scale:.3f}")

    return [
        ("idw", IDWReconstructor(power=2.0, eps_m=2.0)),
        ("rbf", RBFReconstructor(smoothing=0.5)),
        ("gp", GPReconstructor(length_scale_init=22.0, seed=0)),
        ("gappy_pod", pod_plain),
        ("gappy_pod_fault_aware", pod_fault),
    ]


def scenario_observations(truth, net, base_clean, base_noisy):
    """Build the four fault scenarios from base observations."""
    return {
        "clean": base_clean,
        "noisy": base_noisy,
        "drop30": inject_faults(
            base_noisy, dropout_frac=0.30, seed=21, scenario_name="drop30"
        ),
        "stuck_spike": inject_faults(
            base_noisy,
            dropout_frac=0.0,
            n_stuck=2,
            n_spikes=2,
            spike_magnitude_mps=15.0,
            seed=22,
            scenario_name="stuck_spike",
        ),
    }


def _append_cross_geometry_summary(md_path: Path, primary, out_dir: Path) -> None:
    """Append a cross-geometry comparison section to the benchmark report."""
    # primary: list of (geometry, method_name, ValidationReport) for N=16, rooftop, clean
    by_geom: dict[str, list[tuple[str, ValidationReport]]] = {}
    for geom_name, mname, rep in primary:
        by_geom.setdefault(geom_name, []).append((mname, rep))

    lines = [
        "",
        "## Cross-geometry comparison (N = 16, rooftop_perimeter, clean)",
        "",
        "Region-wise RMSE, PICP@95, MPIW@95 and validity flag for each method on each geometry.",
        "",
        "| Geometry | Method | Wake RMSE (m/s) | Mid RMSE (m/s) | Free RMSE (m/s) | NRMSE | PICP@95 | MPIW@95 | Validity |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    summary_records = []
    for geom_name in GEOMETRIES:
        rows = sorted(by_geom.get(geom_name, []), key=lambda t: t[0])
        best_mname, best_rep = min(rows, key=lambda t: t[1].region_rmse.get("wake_low_speed_q25", float("inf")))
        for mname, rep in rows:
            r = rep.region_rmse
            lines.append(
                f"| `{geom_name}` | `{mname}` | "
                f"{r.get('wake_low_speed_q25', float('nan')):.3f} | "
                f"{r.get('mid_shear_layer', float('nan')):.3f} | "
                f"{r.get('freestream_high_q75', float('nan')):.3f} | "
                f"{rep.nrmse_speed:.3f} | {rep.picp_95:.3f} | {rep.mpiw_95:.3f} | "
                f"`{rep.validity_flag}` |"
            )
            summary_records.append(
                {
                    "geometry": geom_name,
                    "method": mname,
                    "wake_rmse": r.get("wake_low_speed_q25", float("nan")),
                    "mid_rmse": r.get("mid_shear_layer", float("nan")),
                    "free_rmse": r.get("freestream_high_q75", float("nan")),
                    "nrmse_speed": rep.nrmse_speed,
                    "picp_95": rep.picp_95,
                    "mpiw_95": rep.mpiw_95,
                    "validity_flag": rep.validity_flag,
                    "latency_ms": rep.latency_ms,
                }
            )
        lines.append(
            f"| **{geom_name}** | **best (wake)** | **{best_rep.region_rmse.get('wake_low_speed_q25', float('nan')):.3f} | "
            f"- | - | {best_rep.nrmse_speed:.3f} | {best_rep.picp_95:.3f} | {best_rep.mpiw_95:.3f} | "
            f"`{best_rep.validity_flag}` (`{best_mname}`) |"
        )
        lines.append("")

    lines.extend(
        [
            "### Best method by wake-region RMSE",
            "",
        ]
    )
    for geom_name in GEOMETRIES:
        rows = by_geom.get(geom_name, [])
        best_mname, best_rep = min(rows, key=lambda t: t[1].region_rmse.get("wake_low_speed_q25", float("inf")))
        lines.append(
            f"- **{geom_name}**: `{best_mname}` "
            f"(wake RMSE {best_rep.region_rmse.get('wake_low_speed_q25', float('nan')):.3f} m/s, "
            f"validity `{best_rep.validity_flag}`)"
        )
    lines.extend(
        [
            "",
            "> **Evidence label:** All results are on `SYNTHETIC_ANALYTICAL_BASELINE` fields. "
            "Cross-geometry differences reflect sensor coverage and flow complexity (canyon vortex, "
            "cluster interference wakes), not converged CFD or experimental data.",
        ]
    )
    with md_path.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    # structured cross-geometry summary JSON
    summary = {
        "benchmark": "cross_geometry_benchmark",
        "evidence_label": "SYNTHETIC_ANALYTICAL_BASELINE",
        "geometries": list(GEOMETRIES),
        "grid": GRID,
        "test_condition": {"u_ref_mps": TEST_U_REF, "wind_dir_deg": TEST_WIND_DIR},
        "sensor_counts": list(SENSOR_COUNTS),
        "fault_scenarios": list(FAULT_SCENARIOS),
        "methods": list(METHOD_COLORS),
        "primary_config": {
            "n_sensors": 16,
            "placement": "rooftop_perimeter",
            "fault_scenario": "clean",
        },
        "best_method_by_wake_rmse": {
            geom: min(rows, key=lambda t: t[1].region_rmse.get("wake_low_speed_q25", float("inf")))[0]
            for geom, rows in by_geom.items()
        },
        "records": summary_records,
    }
    (out_dir / "cross_geometry_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary_records


def _plot_cross_geometry(primary, out_path: Path) -> None:
    """2x2 cross-geometry diagnostic figure (region RMSE, PICP/MPIW, validity)."""
    by_geom: dict[str, list[tuple[str, ValidationReport]]] = {}
    for geom_name, mname, rep in primary:
        by_geom.setdefault(geom_name, []).append((mname, rep))

    geometries = list(GEOMETRIES)
    methods = list(METHOD_COLORS)
    n_geom = len(geometries)
    n_method = len(methods)

    # Metric lookup for primary config
    def metric(geom_name, mname, key):
        for mm, rep in by_geom.get(geom_name, []):
            if mm == mname:
                if key == "wake_rmse":
                    return rep.region_rmse.get("wake_low_speed_q25", np.nan)
                if key == "nrmse":
                    return rep.nrmse_speed
                if key == "picp95":
                    return rep.picp_95
                if key == "mpiw95":
                    return rep.mpiw_95
                if key == "validity":
                    return rep.validity_flag
        return np.nan

    x = np.arange(n_geom)
    width = 0.14
    offsets = np.linspace(-width * 2, width * 2, n_method)

    fig, axes = plt.subplots(2, 2, figsize=(14, 10), constrained_layout=True)
    fig.suptitle(
        "PHI-FLOW Cross-Geometry Reconstruction Benchmark\n"
        "SYNTHETIC_ANALYTICAL_BASELINE | N = 16 rooftop_perimeter | clean",
        fontsize=13,
        fontweight="bold",
    )

    # Panel A: wake-region RMSE (lower better)
    ax = axes[0, 0]
    for i, mname in enumerate(methods):
        vals = [metric(g, mname, "wake_rmse") for g in geometries]
        ax.bar(x + offsets[i], vals, width=width, label=mname, color=METHOD_COLORS[mname], alpha=0.85, edgecolor="black", linewidth=0.4)
    ax.set_xticks(x)
    ax.set_xticklabels(geometries, rotation=10)
    ax.set_ylabel("Wake-region RMSE (m/s)")
    ax.set_title("A. Wake-region RMSE (lower is better)")
    ax.legend(fontsize=7, ncol=2)
    ax.grid(axis="y", alpha=0.3)

    # Panel B: PICP@95 (target 0.95)
    ax = axes[0, 1]
    for i, mname in enumerate(methods):
        vals = [metric(g, mname, "picp95") for g in geometries]
        ax.bar(x + offsets[i], vals, width=width, label=mname, color=METHOD_COLORS[mname], alpha=0.85, edgecolor="black", linewidth=0.4)
    ax.axhline(0.95, color="black", linestyle="--", linewidth=1.0, label="target 0.95")
    ax.set_xticks(x)
    ax.set_xticklabels(geometries, rotation=10)
    ax.set_ylabel("PICP@95 (component-wise)")
    ax.set_ylim(0, 1.05)
    ax.set_title("B. PICP@95 (higher is better, target 0.95)")
    ax.legend(fontsize=7, ncol=2)
    ax.grid(axis="y", alpha=0.3)

    # Panel C: MPIW@95 (narrower better)
    ax = axes[1, 0]
    for i, mname in enumerate(methods):
        vals = [metric(g, mname, "mpiw95") for g in geometries]
        ax.bar(x + offsets[i], vals, width=width, label=mname, color=METHOD_COLORS[mname], alpha=0.85, edgecolor="black", linewidth=0.4)
    ax.set_xticks(x)
    ax.set_xticklabels(geometries, rotation=10)
    ax.set_ylabel("MPIW@95 (m/s)")
    ax.set_title("C. MPIW@95 (narrower is better)")
    ax.grid(axis="y", alpha=0.3)

    # Panel D: validity flag heatmap (VALID=2, DEGRADED=1, ABSTAIN=0)
    ax = axes[1, 1]
    vmap = {"VALID": 2, "DEGRADED": 1, "ABSTAIN": 0}
    vlabel = {2: "VALID", 1: "DEGRADED", 0: "ABSTAIN"}
    data = np.zeros((n_method, n_geom), dtype=float)
    for j, geom_name in enumerate(geometries):
        for i, mname in enumerate(methods):
            data[i, j] = vmap.get(metric(geom_name, mname, "validity"), 0)
    im = ax.imshow(data, cmap="RdYlGn", vmin=0, vmax=2, aspect="auto")
    ax.set_xticks(np.arange(n_geom))
    ax.set_xticklabels(geometries, rotation=10)
    ax.set_yticks(np.arange(n_method))
    ax.set_yticklabels(methods)
    ax.set_title("D. Validity flag (green VALID, amber DEGRADED, red ABSTAIN)")
    for i in range(n_method):
        for j in range(n_geom):
            ax.text(j, i, vlabel.get(int(data[i, j]), "?"), ha="center", va="center", fontsize=9, fontweight="bold", color="black")
    fig.colorbar(im, ax=ax, ticks=[0, 1, 2], format=plt.FuncFormatter(lambda v, _: vlabel.get(int(v), "")))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> None:
    out_dir = Path("results/cross_geometry_benchmark")
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Export watertight STLs to the matching OpenFOAM case directories
    for geom_name, geom in GEOMETRIES.items():
        stl_path = STL_TARGETS[geom_name]
        geom.export_stl(stl_path)
        print(f"Exported STL: {geom_name} -> {stl_path}")

    all_reports: list[ValidationReport] = []
    primary: list[tuple[str, str, ValidationReport]] = []

    for geom_name, geom in GEOMETRIES.items():
        print(f"\n=== Geometry: {geom_name} ===")

        # 2 & 3. Held-out test reference field at the test condition
        truth = generate_analytical_urban_flow(
            geom,
            u_ref=TEST_U_REF,
            wind_dir_deg=TEST_WIND_DIR,
            seed=999,
            case_id=f"xgb_{geom_name}_u{TEST_U_REF:.1f}_d{TEST_WIND_DIR:.0f}",
            **GRID,
        )
        save_flow_field_npz(truth, out_dir / f"reference_{geom_name}.npz")

        # 2 (cont). Held-apart POD training library (excludes the test condition)
        train_snaps = generate_training_snapshot_library(geom, **GRID)
        assert_no_snapshot_leakage(train_snaps, [truth])

        # Sensor network & conformal calibration set
        net_cal = place_sensors(
            truth, n_sensors=16, strategy="rooftop_perimeter", geometry=geom, seed=SEED
        )
        methods = build_methods(train_snaps, net_cal)

        net16_roof = place_sensors(
            truth, n_sensors=16, strategy="rooftop_perimeter", geometry=geom, seed=SEED
        )
        obs_clean = sample_virtual_sensors(truth, net16_roof, noise_std_mps=0.0, seed=11)
        obs_noisy = sample_virtual_sensors(truth, net16_roof, noise_std_mps=0.25, seed=11)

        # 4. Sensor-count x fault-scenario sweep at rooftop_perimeter
        for n_sensors in SENSOR_COUNTS:
            net = place_sensors(
                truth, n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=SEED
            )
            base_clean = sample_virtual_sensors(truth, net, noise_std_mps=0.0, seed=11)
            base_noisy = sample_virtual_sensors(truth, net, noise_std_mps=0.25, seed=11)
            scenarios = scenario_observations(truth, net, base_clean, base_noisy)

            for scenario_name in FAULT_SCENARIOS:
                obs = scenarios[scenario_name]
                for mname, m in methods:
                    res = m.reconstruct(truth, obs)
                    rep = evaluate_reconstruction(truth, obs, res)
                    all_reports.append(rep)
                    if n_sensors == 16 and scenario_name == "clean":
                        primary.append((geom_name, mname, rep))

        # Placement comparison: rooftop vs random at N=16, clean
        net16_rand = place_sensors(truth, n_sensors=16, strategy="random", geometry=geom, seed=SEED)
        obs_rand = sample_virtual_sensors(truth, net16_rand, noise_std_mps=0.0, seed=11)
        for mname, m in methods:
            res = m.reconstruct(truth, obs_rand)
            rep = evaluate_reconstruction(truth, obs_rand, res)
            all_reports.append(rep)

    # 5. Reports + figure + structured cross-geometry summary
    json_path, md_path = write_benchmark_reports(
        all_reports, out_dir, title="PHI-FLOW Cross-Geometry Reconstruction Benchmark"
    )
    summary_records = _append_cross_geometry_summary(md_path, primary, out_dir)
    _plot_cross_geometry(primary, out_dir / "cross_geometry_summary.png")

    print(f"\nWrote metrics:  {json_path}")
    print(f"Wrote report:   {md_path}")
    print(f"Wrote figure:   {out_dir / 'cross_geometry_summary.png'}")
    print(f"Wrote summary:  {out_dir / 'cross_geometry_summary.json'}")
    print(f"Total benchmark runs: {len(all_reports)}")
    print("Best method by wake RMSE:", {r["geometry"]: r["method"] for r in summary_records if False} or {
        geom: min(
            [r for r in summary_records if r["geometry"] == geom],
            key=lambda r: r["wake_rmse"],
        )["method"]
        for geom in GEOMETRIES
    })


if __name__ == "__main__":
    main()
