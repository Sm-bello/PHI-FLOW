"""PHI-FLOW v0.3.0 — Phase 1 (CFD LODO), Phase 2 (200-seed MC + 7 Faults), Phase 3 (Conformal UQ).

NO tuning on test data.
Strict 3-way direction split per fold: POD fit directions != calibration direction != test direction.
Hard snapshot-leakage assertion runs before every fold.
All plots and tables carry explicit data-source label `CFD_RANS`.

Usage:
    PYTHONPATH=src python experiments/run_phase1_phase2_phase3.py
"""

from __future__ import annotations

import json
from pathlib import Path
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from phi_flow.contracts import FlowField, SensorHealth
from phi_flow.geometry import make_isolated_building
from phi_flow.reconstruction import (
    FaultAwareGappyPODReconstructor,
    GappyPODReconstructor,
    GPReconstructor,
    IDWReconstructor,
    RBFReconstructor,
)
from phi_flow.reference import load_openfoam_sample_csv
from phi_flow.sensors import inject_typed_faults, place_sensors, sample_virtual_sensors
from phi_flow.validation import (
    assert_no_snapshot_leakage,
    bootstrap_summary,
    compute_region_coverage,
    compute_reliability_diagram,
    evaluate_reconstruction,
)


def load_cfd_directions(cfd_root: Path) -> list[tuple[int, FlowField]]:
    geom = make_isolated_building(20.0, 10.0)
    dirs = sorted(
        [int(p.name.split("_")[1]) for p in cfd_root.iterdir() if p.is_dir() and p.name.startswith("dir_")]
    )
    out: list[tuple[int, FlowField]] = []
    for d in dirs:
        csv_p = cfd_root / f"dir_{d}" / "enu_grid_3d_k_p_U.csv"
        if not csv_p.exists():
            continue
        ff = load_openfoam_sample_csv(
            csv_p,
            geometry=geom,
            case_id=f"openfoam_v2406_dir_{d}deg",
            source_type="CFD_RANS",
            boundary_conditions={
                "wind_dir_deg_toward": d,
                "u_ref_mps": 8.0,
                "z_ref_m": 20.0,
                "z0_m": 0.05,
                "Ks_m": 0.49,
                "Cs": 1.0,
                "turbulence_model": "realizableKE",
                "inlet_bc": "atmBoundaryLayerInlet (Richards-Hoxey)",
                "discretization": "upwind(100)->linearUpwind(450)",
            },
            mesh_info={"cells": 52744, "domain_m": "[-100,100]^2 x [0,100]", "wake_refinement_level": 1},
        )
        out.append((d, ff))
    return out


def main() -> None:
    cfd_root = Path("results/openfoam_multidir/quadrant")
    out_dir = Path("results/cfd_lodo_v03")
    out_dir.mkdir(parents=True, exist_ok=True)
    geom = make_isolated_building(20.0, 10.0)

    loaded = load_cfd_directions(cfd_root)
    if len(loaded) < 4:
        raise RuntimeError(f"Need >=4 CFD directions in {cfd_root}, found {len(loaded)}")
    print(f"Loaded {len(loaded)} CFD_RANS directions: {[d for d, _ in loaded]}")

    # ---------------- PHASE 1 + 3: Leave-One-Direction-Out with 3-way fit/cal/test split ----------------
    n_sensors = 16
    noise_std = 0.25
    lodo_rows: list[dict] = []
    rel_acc: dict[float, list[float]] = {0.50: [], 0.80: [], 0.90: [], 0.95: []}
    rel_uncal: dict[float, list[float]] = {0.50: [], 0.80: [], 0.90: [], 0.95: []}
    reg_cov_acc: dict[str, list[float]] = {"wake_low_speed_q25": [], "mid_shear_layer": [], "freestream_high_q75": []}
    raw_conf_scales: list[float] = []

    n_dir = len(loaded)
    for test_idx in range(n_dir):
        test_deg, test_ff = loaded[test_idx]
        # Deterministic separate calibration direction (never test, never in POD fit)
        cal_idx = (test_idx + 1) % n_dir
        cal_deg, cal_ff = loaded[cal_idx]
        fit_fields = [ff for i, (_, ff) in enumerate(loaded) if i not in (test_idx, cal_idx)]

        # Hard leakage guards
        assert_no_snapshot_leakage(fit_fields, [test_ff])
        assert_no_snapshot_leakage(fit_fields, [cal_ff])
        assert_no_snapshot_leakage([cal_ff], [test_ff])

        net = place_sensors(test_ff, n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=42)
        obs_test = sample_virtual_sensors(test_ff, net, noise_std_mps=noise_std, seed=100 + test_idx)
        obs_cal = sample_virtual_sensors(cal_ff, net, noise_std_mps=noise_std, seed=200 + test_idx)

        n_modes = min(4, len(fit_fields) - 1)
        pod_plain = GappyPODReconstructor(n_modes=n_modes, ridge=0.15).fit(fit_fields)
        pod_cal = FaultAwareGappyPODReconstructor(n_modes=n_modes, ridge=0.15, innov_thresh=3.2).fit(fit_fields)
        # Snapshot uncalibrated reliability first
        res_uncal = pod_cal.reconstruct(test_ff, obs_test)
        for row in compute_reliability_diagram(test_ff, obs_test, res_uncal):
            rel_uncal[row["nominal"]].append(row["empirical"])

        raw_scale = pod_cal.calibrate_conformal([cal_ff], [obs_cal], target_coverage=0.95)
        raw_conf_scales.append(raw_scale)

        models = [
            IDWReconstructor(power=2.0, eps_m=2.0),
            RBFReconstructor(smoothing=0.5),
            GPReconstructor(length_scale_init=22.0, seed=test_idx),
            pod_plain,
            pod_cal,
        ]
        for m in models:
            res = m.reconstruct(test_ff, obs_test)
            rep = evaluate_reconstruction(test_ff, obs_test, res)
            rc = compute_region_coverage(test_ff, obs_test, res, nominal=0.95)
            lodo_rows.append(
                {
                    "test_dir_deg": test_deg,
                    "cal_dir_deg": cal_deg,
                    "method": m.name,
                    "rmse_speed": rep.rmse_speed,
                    "nrmse_speed": rep.nrmse_speed,
                    "wake_rmse": rep.region_rmse["wake_low_speed_q25"],
                    "shear_rmse": rep.region_rmse["mid_shear_layer"],
                    "free_rmse": rep.region_rmse["freestream_high_q75"],
                    "div_residual_norm": rep.div_residual_norm,
                    "picp_95": rep.picp_95,
                    "mpiw_95": rep.mpiw_95,
                    "gaussian_nll": rep.gaussian_nll,
                    "latency_ms": rep.latency_ms,
                    "validity_flag": rep.validity_flag,
                    "region_cov_95": rc,
                    "raw_conformal_scale": raw_scale if m.name == "gappy_pod_fault_aware" else None,
                }
            )
            if m.name == "gappy_pod_fault_aware":
                for row in compute_reliability_diagram(test_ff, obs_test, res):
                    rel_acc[row["nominal"]].append(row["empirical"])
                for k, v in rc.items():
                    reg_cov_acc[k].append(v)

    lodo_summary: dict[str, dict] = {}
    for m_name in ("idw", "rbf", "gp", "gappy_pod", "gappy_pod_fault_aware"):
        sub = [r for r in lodo_rows if r["method"] == m_name]
        lodo_summary[m_name] = {
            metric: bootstrap_summary([r[metric] for r in sub])
            for metric in ("rmse_speed", "nrmse_speed", "wake_rmse", "picp_95", "mpiw_95", "gaussian_nll", "latency_ms")
        }

    # ---------------- PHASE 2: 200-seed Monte Carlo on held-out 45 deg (oblique) CFD case ----------------
    test_pos = next((i for i, (d, _) in enumerate(loaded) if d == 45), len(loaded) // 2)
    cal_pos = (test_pos + 1) % len(loaded)
    mc_test_deg, mc_test_ff = loaded[test_pos]
    mc_cal_deg, mc_cal_ff = loaded[cal_pos]
    mc_fit = [ff for i, (_, ff) in enumerate(loaded) if i not in (test_pos, cal_pos)]
    assert_no_snapshot_leakage(mc_fit, [mc_test_ff, mc_cal_ff])

    n_mc = 200
    mc_results: dict[str, dict[str, list[float]]] = {
        m: {"rmse": [], "wake_rmse": [], "picp_95": [], "mpiw_95": [], "latency_ms": [], "flagged_healthy": [], "sys_downgraded": []}
        for m in ("idw", "rbf", "gappy_pod", "gappy_pod_fault_aware")
    }
    pod_mc_plain = GappyPODReconstructor(n_modes=min(4, len(mc_fit) - 1), ridge=0.15).fit(mc_fit)
    pod_mc_fa = FaultAwareGappyPODReconstructor(n_modes=min(4, len(mc_fit) - 1), ridge=0.15, innov_thresh=3.2).fit(mc_fit)
    net_cal_mc = place_sensors(mc_cal_ff, n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=0)
    obs_cal_mc = sample_virtual_sensors(mc_cal_ff, net_cal_mc, noise_std_mps=noise_std, seed=999)
    raw_mc_scale = pod_mc_fa.calibrate_conformal([mc_cal_ff], [obs_cal_mc], target_coverage=0.95)

    for s in range(n_mc):
        # Mix placement seed (random) & noise realization across 200 Monte Carlo draws
        net_s = place_sensors(mc_test_ff, n_sensors=n_sensors, strategy="random", geometry=geom, seed=1000 + s)
        obs_s = sample_virtual_sensors(mc_test_ff, net_s, noise_std_mps=noise_std, seed=2000 + s)
        for m_obj in (IDWReconstructor(power=2.0, eps_m=2.0), RBFReconstructor(smoothing=0.5), pod_mc_plain, pod_mc_fa):
            res = m_obj.reconstruct(mc_test_ff, obs_s)
            rep = evaluate_reconstruction(mc_test_ff, obs_s, res)
            d = mc_results[m_obj.name]
            d["rmse"].append(rep.rmse_speed)
            d["wake_rmse"].append(rep.region_rmse["wake_low_speed_q25"])
            d["picp_95"].append(rep.picp_95)
            d["mpiw_95"].append(rep.mpiw_95)
            d["latency_ms"].append(rep.latency_ms)
            if m_obj.name == "gappy_pod_fault_aware":
                d["flagged_healthy"].append(float(res.notes.get("n_flagged_faults", 0)) / n_sensors)
                d["sys_downgraded"].append(1.0 if res.validity_flag != "VALID" and res.validity_flag.value != "VALID" else 0.0)

    mc_summary = {
        m: {k: bootstrap_summary(v) for k, v in vals.items() if v}
        for m, vals in mc_results.items()
    }
    mc_summary["gappy_pod_fault_aware"]["latency_percentiles_ms"] = {
        "p50": float(np.percentile(mc_results["gappy_pod_fault_aware"]["latency_ms"], 50)),
        "p95": float(np.percentile(mc_results["gappy_pod_fault_aware"]["latency_ms"], 95)),
        "p99": float(np.percentile(mc_results["gappy_pod_fault_aware"]["latency_ms"], 99)),
    }

    # ---------------- PHASE 2: Fault detection rate vs fault magnitude (all 7 fault types) ----------------
    fault_types = ("dropout", "stuck_zero", "stuck_last", "spike", "drift", "bias", "misplaced")
    magnitudes = (0.5, 1.0, 2.0, 4.0, 8.0, 12.0)
    n_fault_trials = 50
    detection_curves: dict[str, list[dict]] = {}
    for ft in fault_types:
        curve = []
        mags_iter = (0.0,) if ft in ("dropout", "stuck_zero", "misplaced") else magnitudes
        for mag in mags_iter:
            tp, fn, fp, tn = 0, 0, 0, 0
            rmses = []
            covs = []
            for t in range(n_fault_trials):
                net_t = place_sensors(mc_test_ff, n_sensors=n_sensors, strategy="random", geometry=geom, seed=5000 + t)
                base_t = sample_virtual_sensors(mc_test_ff, net_t, noise_std_mps=noise_std, seed=6000 + t)
                # Use a different direction snapshot as stale "last_values" for stuck_last
                stale = sample_virtual_sensors(mc_cal_ff, net_t, noise_std_mps=noise_std, seed=7000 + t).values
                obs_f, subtypes = inject_typed_faults(
                    base_t, fault_type=ft, count=2, magnitude=mag, seed=8000 + t, truth_field=mc_test_ff, last_values=stale
                )
                res_f = pod_mc_fa.reconstruct(mc_test_ff, obs_f)
                rep_f = evaluate_reconstruction(mc_test_ff, obs_f, res_f)
                rmses.append(rep_f.rmse_speed)
                covs.append(rep_f.picp_95)
                diag = res_f.notes["sensor_diagnostics"]
                for st, dg in zip(subtypes, diag):
                    is_fault = st != "none"
                    is_flag = bool(dg["flagged"])
                    if is_fault and is_flag:
                        tp += 1
                    elif is_fault and not is_flag:
                        fn += 1
                    elif not is_fault and is_flag:
                        fp += 1
                    else:
                        tn += 1
            curve.append(
                {
                    "magnitude_mps": float(mag),
                    "detection_rate": float(tp / max(tp + fn, 1)),
                    "false_alarm_rate": float(fp / max(fp + tn, 1)),
                    "rmse_mean": float(np.mean(rmses)),
                    "picp_95_mean": float(np.mean(covs)),
                }
            )
        detection_curves[ft] = curve

    # ---------------- Plots (every plot visibly labelled CFD_RANS) ----------------
    # 1. LODO & 200-seed MC summary
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.7), constrained_layout=True)
    fig.suptitle("PHI-FLOW v0.3.0 [CFD_RANS · OpenFOAM v2406] — LODO & 200-seed Monte Carlo", fontweight="bold")

    m_order = ["idw", "rbf", "gp", "gappy_pod", "gappy_pod_fault_aware"]
    means = [lodo_summary[m]["rmse_speed"]["mean"] for m in m_order]
    lo = [means[i] - lodo_summary[m_order[i]]["rmse_speed"]["ci95_low"] for i in range(len(m_order))]
    hi = [lodo_summary[m_order[i]]["rmse_speed"]["ci95_high"] - means[i] for i in range(len(m_order))]
    axes[0].bar(np.arange(len(m_order)), means, yerr=[lo, hi], capsize=4, color=["#64748b", "#f97316", "#22c55e", "#0ea5e9", "#0369a1"])
    axes[0].set_xticks(np.arange(len(m_order)))
    axes[0].set_xticklabels(["IDW", "RBF", "GP", "POD", "FA-POD"], fontsize=8)
    axes[0].set_ylabel("RMSE (m/s) [mean, 95% boot CI]")
    axes[0].set_title(f"LODO ({n_dir} held-out CFD dirs)")
    axes[0].grid(axis="y", alpha=0.3)

    axes[1].hist(mc_results["gappy_pod_fault_aware"]["rmse"], bins=24, alpha=0.75, color="#0284c7", label="FA-POD")
    axes[1].hist(mc_results["idw"]["rmse"], bins=24, alpha=0.55, color="#94a3b8", label="IDW")
    axes[1].set_title(f"200-seed MC RMSE (dir={mc_test_deg}°, N=16)")
    axes[1].set_xlabel("RMSE (m/s)")
    axes[1].set_ylabel("Count")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.3)

    axes[2].hist(mc_results["gappy_pod_fault_aware"]["picp_95"], bins=20, alpha=0.8, color="#16a34a", label="FA-POD")
    axes[2].axvline(0.95, color="k", ls="--", lw=1.3, label="Nominal 0.95")
    axes[2].set_title(f"200-seed MC PICP@95 (raw cal scale={raw_mc_scale:.2f})")
    axes[2].set_xlabel("Empirical 95% coverage")
    axes[2].legend(fontsize=8)
    axes[2].grid(alpha=0.3)
    fig.savefig(out_dir / "lodo_and_mc.png", dpi=150)
    plt.close(fig)

    # 2. Fault detection vs magnitude
    fig, ax = plt.subplots(figsize=(8.5, 4.8), constrained_layout=True)
    for ft in ("spike", "drift", "bias"):
        pts = detection_curves[ft]
        ax.plot([p["magnitude_mps"] for p in pts], [p["detection_rate"] for p in pts], marker="o", lw=2, label=ft)
    # Show parameter-free fault types as dashed reference markers at x=12
    for ft, mk, col in (("stuck_zero", "s", "#dc2626"), ("stuck_last", "^", "#7c3aed"), ("misplaced", "D", "#0f766e"), ("dropout", "x", "#334155")):
        dr = detection_curves[ft][0]["detection_rate"]
        ax.axhline(dr, ls=":", lw=1.2, color=col, alpha=0.85, label=f"{ft} ({dr:.0%})")
    ax.set_title("PHI-FLOW v0.3.0 [CFD_RANS] — Fault Detection Rate vs Magnitude (dir=45°, 50 trials/pt)")
    ax.set_xlabel("Fault magnitude (m/s)")
    ax.set_ylabel("Sensor-level detection rate (TPR)")
    ax.set_ylim(-0.03, 1.05)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, ncol=2)
    fig.savefig(out_dir / "fault_detection_vs_magnitude.png", dpi=150)
    plt.close(fig)

    # 3. Reliability diagram (uncalibrated vs split-conformal calibrated across LODO)
    noms = [0.50, 0.80, 0.90, 0.95]
    emp_uncal = [float(np.mean(rel_uncal[n])) for n in noms]
    emp_cal = [float(np.mean(rel_acc[n])) for n in noms]
    fig, ax = plt.subplots(figsize=(6.0, 5.2), constrained_layout=True)
    ax.plot([0.4, 1.0], [0.4, 1.0], "k--", lw=1.2, label="Ideal calibration")
    ax.plot(noms, emp_uncal, "o-", lw=2, color="#f59e0b", label="Uncalibrated FA-POD")
    ax.plot(noms, emp_cal, "s-", lw=2, color="#0284c7", label="Split-conformal FA-POD")
    ax.set_title("PHI-FLOW v0.3.0 [CFD_RANS] — Reliability Diagram\n(LODO held-out wind directions, marginal coverage)")
    ax.set_xlabel("Nominal coverage")
    ax.set_ylabel("Empirical coverage (withheld fluid points)")
    ax.set_xlim(0.45, 1.0)
    ax.set_ylim(0.40, 1.02)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.5)
    fig.savefig(out_dir / "reliability_diagram.png", dpi=150)
    plt.close(fig)

    # ---------------- Save JSON + Markdown Report ----------------
    payload = {
        "data_source": "CFD_RANS",
        "solver": "OpenFOAM v2406 (simpleFoam, realizableKE, 52,744 cells)",
        "directions_deg": [d for d, _ in loaded],
        "n_monte_carlo": n_mc,
        "mc_test_dir_deg": mc_test_deg,
        "mc_cal_dir_deg": mc_cal_deg,
        "raw_conformal_scales_lodo": raw_conf_scales,
        "raw_conformal_scale_mc": raw_mc_scale,
        "lodo_rows": lodo_rows,
        "lodo_summary": lodo_summary,
        "mc_summary": mc_summary,
        "reliability_diagram": {
            "nominal": noms,
            "empirical_uncalibrated": emp_uncal,
            "empirical_calibrated": emp_cal,
        },
        "region_coverage_95_lodo_fa_pod": {k: bootstrap_summary(v) for k, v in reg_cov_acc.items()},
        "fault_detection_curves": detection_curves,
    }
    (out_dir / "metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    md = [
        "# PHI-FLOW v0.3.0 — CFD_RANS LODO, 200-seed Monte Carlo & Conformal Calibration Report",
        "",
        "> **Data-source label:** `CFD_RANS` — OpenFOAM v2406 `simpleFoam` (`realizableKE`, 52,744 cells, symmetric square domain `[-100,100]^2 x [0,100] m`, `z0=0.05 m`, `Ks=0.49 m <= z_p`, `Cs=1.0`, two-stage upwind→linearUpwind).",
        "> **Uncertainty note:** Split-conformal coverage reported here is **marginal** and **calibrated** on held-out directions — it is **NOT guaranteed** under distribution shift (unseen geometries or unmodeled fault regimes) and is **NOT certified** for aviation safety.",
        "",
        "## 1. Leave-One-Direction-Out (LODO) Summary (3-way Fit / Cal / Test Split)",
        "",
        "| Method | RMSE (m/s) mean [95% CI] | Wake RMSE (m/s) | PICP@95 mean [p5, p95] | MPIW@95 (m/s) | Latency p50/p95 (ms) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for m in m_order:
        s = lodo_summary[m]
        lat_vals = [r["latency_ms"] for r in lodo_rows if r["method"] == m]
        md.append(
            f"| `{m}` | {s['rmse_speed']['mean']:.3f} [{s['rmse_speed']['ci95_low']:.3f}, {s['rmse_speed']['ci95_high']:.3f}] "
            f"| {s['wake_rmse']['mean']:.3f} | {s['picp_95']['mean']:.3f} [{s['picp_95']['p5']:.3f}, {s['picp_95']['p95']:.3f}] "
            f"| {s['mpiw_95']['mean']:.3f} | {np.percentile(lat_vals, 50):.2f} / {np.percentile(lat_vals, 95):.2f} |"
        )
    md.extend(
        [
            "",
            f"Raw split-conformal scales found across LODO folds (no `max(1.0, ...)` floor): `{[round(x, 3) for x in raw_conf_scales]}`.",
            "",
            f"## 2. 200-Seed Monte Carlo (`dir={mc_test_deg}°`, `cal={mc_cal_deg}°`, random `N=16` placement, `σ=0.25 m/s`)",
            "",
            "| Method | RMSE mean ± std [p5, p95] | Wake RMSE mean | PICP@95 mean [p5, p95] | Latency p50/p95/p99 (ms) |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for m in ("idw", "rbf", "gappy_pod", "gappy_pod_fault_aware"):
        ms = mc_summary[m]
        lv = mc_results[m]["latency_ms"]
        md.append(
            f"| `{m}` | {ms['rmse']['mean']:.3f} ± {ms['rmse']['std']:.3f} [{ms['rmse']['p5']:.3f}, {ms['rmse']['p95']:.3f}] "
            f"| {ms['wake_rmse']['mean']:.3f} | {ms['picp_95']['mean']:.3f} [{ms['picp_95']['p5']:.3f}, {ms['picp_95']['p95']:.3f}] "
            f"| {np.percentile(lv, 50):.2f} / {np.percentile(lv, 95):.2f} / {np.percentile(lv, 99):.2f} |"
        )
    far_s = mc_summary["gappy_pod_fault_aware"]["flagged_healthy"]["mean"]
    deg_s = mc_summary["gappy_pod_fault_aware"]["sys_downgraded"]["mean"]
    md.extend(
        [
            "",
            f"**Fault-free False-Alarm Rate (200 seeds, `gappy_pod_fault_aware`):** sensor-level `{far_s:.1%}`, system-level downgrade `{deg_s:.1%}`.",
            "",
            "## 3. Reliability Diagram (LODO, Withheld Fluid Points)",
            "",
            "| Nominal | Uncalibrated FA-POD | Split-Conformal FA-POD |",
            "|---:|---:|---:|",
        ]
    )
    for n, u_v, c_v in zip(noms, emp_uncal, emp_cal):
        md.append(f"| {n:.0%} | {u_v:.3f} | {c_v:.3f} |")
    md.extend(
        [
            "",
            "## 4. Per-Region 95% Coverage (LODO, Split-Conformal FA-POD)",
            "",
            "| Region | Mean Coverage | p5 | p95 |",
            "|---|---:|---:|---:|",
        ]
    )
    for rk, rv in reg_cov_acc.items():
        bs = bootstrap_summary(rv)
        md.append(f"| `{rk}` | {bs['mean']:.3f} | {bs['p5']:.3f} | {bs['p95']:.3f} |")
    md.extend(
        [
            "",
            "## 5. Fault Detection Rate (50 trials/pt, `dir=45°`, 2 faulty sensors out of 16)",
            "",
            "| Fault Type | Mag (m/s) | Detection Rate | False-Alarm Rate | RMSE (m/s) | PICP@95 |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for ft, pts in detection_curves.items():
        for p in pts:
            md.append(
                f"| `{ft}` | {p['magnitude_mps']:.1f} | {p['detection_rate']:.1%} | {p['false_alarm_rate']:.1%} "
                f"| {p['rmse_mean']:.3f} | {p['picp_95_mean']:.3f} |"
            )

    (out_dir / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote Phase 1-3 outputs to {out_dir}")


if __name__ == "__main__":
    main()
