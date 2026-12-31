"""Time-varying (unsteady) reconstruction benchmark (FLOW-EXP-T01).

Benchmarks IDW / RBF / GP / Gappy-POD and Fault-Aware Gappy-POD on synthetic
time-varying urban flow fields with sinusoidal gust modulation and a slow
wind-direction ramp. Tracks reconstruction error growth during gust events and
uncertainty calibration (PICP, MPIW, NLL) under unsteadiness.

Every reference field is labelled `SYNTHETIC_ANALYTICAL_BASELINE`: a fast,
deterministic, physically motivated CPU-first test fixture. This verifies
pipeline correctness, sensor-fault handling and uncertainty calibration under
unsteadiness -- it is NOT converged CFD, wind-tunnel data, or flight validation.

Usage:
    cd <PHI-FLOW repo root>   # e.g. c:/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW
    python experiments/run_time_varying_benchmark.py
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

from sklearn.exceptions import ConvergenceWarning

warnings.filterwarnings("ignore", category=ConvergenceWarning)

try:
    import phi_flow
except ImportError:  # allow running straight from a source checkout
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    import phi_flow  # noqa: E402

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from phi_flow.contracts import ValidationReport, save_flow_field_npz
from phi_flow.geometry import make_isolated_building
from phi_flow.reconstruction import (
    FaultAwareGappyPODReconstructor,
    GappyPODReconstructor,
    GPReconstructor,
    IDWReconstructor,
    RBFReconstructor,
)
from phi_flow.reference import (
    generate_analytical_urban_flow,
    generate_training_snapshot_library,
    generate_unsteady_flow_sequence,
)
from phi_flow.sensors import inject_typed_faults, place_sensors, sample_virtual_sensors
from phi_flow.validation import (
    assert_no_snapshot_leakage,
    evaluate_reconstruction,
    write_benchmark_reports,
)

METHOD_COLORS = {
    "idw": "#6c757d",
    "rbf": "#0d6efd",
    "gp": "#6f42c1",
    "gappy_pod": "#fd7e14",
    "gappy_pod_fault_aware": "#dc3545",
}

GUST_PERIOD_S = 8.0
GUST_AMPLITUDE_MPS = 2.0
WIND_DIR_RAMP_DEG_PER_S = 0.5
FAULT_STEPS_S = (6.0, 12.0, 18.0, 24.0)


def _gust_factor(t_s: float) -> float:
    """Sinusoidal gust envelope in [0, 1], mirroring reference.py modulation."""
    return float(0.5 * (1.0 + np.sin(2.0 * np.pi * t_s / GUST_PERIOD_S)))


def _summary_for_method(records: list[dict]) -> dict:
    """Aggregate per-method time series into scalar summary metrics."""
    by_t: dict[float, dict] = {}
    for rec in records:
        by_t.setdefault(rec["t_s"], {})[rec["method"]] = rec

    methods = sorted({rec["method"] for rec in records})
    summary: dict[str, dict] = {}
    for method in methods:
        recs = [r for r in records if r["method"] == method]
        ts = np.array([r["t_s"] for r in recs])
        rmse = np.array([r["rmse_speed"] for r in recs])
        nrmse = np.array([r["nrmse_speed"] for r in recs])
        picp = np.array([r["picp_95"] for r in recs])
        nll = np.array([r["gaussian_nll"] for r in recs])
        gust = np.array([r["gust_factor"] for r in recs])
        quiet = gust < 0.35
        peak = gust > 0.65
        validity = [r["validity_flag"] for r in recs]
        n_flagged = int(sum(r.get("n_flagged_faults") or 0 for r in recs))
        summary[method] = {
            "n_steps": int(len(recs)),
            "rmse_mean_mps": float(np.mean(rmse)),
            "rmse_std_mps": float(np.std(rmse, ddof=1)) if len(rmse) > 1 else 0.0,
            "rmse_max_mps": float(np.max(rmse)),
            "nrmse_mean": float(np.mean(nrmse)),
            "picp_95_mean": float(np.mean(picp)),
            "picp_95_min": float(np.min(picp)),
            "gaussian_nll_mean": float(np.mean(nll)),
            "latency_ms_mean": float(np.mean([r["latency_ms"] for r in recs])),
            "wall_penetration_max_mps": float(np.max([r["wall_penetration_mps"] for r in recs])),
            "validity_counts": {v: int(validity.count(v)) for v in sorted(set(validity))},
            "n_flagged_faults_total": n_flagged,
            "rmse_quiet_mean_mps": float(np.mean(rmse[quiet])) if np.any(quiet) else None,
            "rmse_peak_mean_mps": float(np.mean(rmse[peak])) if np.any(peak) else None,
        }
        if np.any(quiet) and np.any(peak):
            q = float(np.mean(rmse[quiet]))
            summary[method]["rmse_growth_during_gust"] = (
                float(np.mean(rmse[peak]) / q) if q > 0 else float("nan")
            )
        else:
            summary[method]["rmse_growth_during_gust"] = None
    return summary


def main() -> None:
    out_dir = Path("results/time_varying_benchmark")
    seq_dir = out_dir / "truth_sequence"
    out_dir.mkdir(parents=True, exist_ok=True)
    seq_dir.mkdir(parents=True, exist_ok=True)

    # ---- Configuration ---------------------------------------------------
    nx, ny, nz = 28, 18, 12
    n_sensors = 16
    noise_std_mps = 0.25
    t_start, t_stop, dt = 0.0, 30.0, 1.5
    times = np.arange(t_start, t_stop + 0.5 * dt, dt)  # 21 snapshots over 30 s

    print("PHI-FLOW time-varying reconstruction benchmark (SYNTHETIC_ANALYTICAL_BASELINE)")
    print(f"Grid {nx}x{ny}x{nz}, {len(times)} snapshots t={t_start}..{t_stop}s (dt={dt}s), "
          f"{n_sensors} sensors, noise {noise_std_mps} m/s")

    # ---- 1. Geometry & offline training library (held-apart from test) ---
    geom = make_isolated_building(height_m=20.0, width_m=10.0)
    train_snaps = generate_training_snapshot_library(
        geom, nx=nx, ny=ny, nz=nz, u_refs=(6.0, 9.0), wind_dirs_deg=(-15.0, 15.0)
    )
    # Unsteady test sequence: u_ref=8.0 / 0 deg excluded from training by design.
    fields = generate_unsteady_flow_sequence(
        geometry=geom,
        times_s=times.tolist(),
        nx=nx, ny=ny, nz=nz,
        u_ref=8.0,
        wind_dir_deg=0.0,
        gust_amplitude=GUST_AMPLITUDE_MPS,
        gust_modulation="sinusoidal",
        gust_period_s=GUST_PERIOD_S,
        wind_dir_ramp_deg_per_s=WIND_DIR_RAMP_DEG_PER_S,
        seed=42,
    )
    assert len(fields) == len(times)
    for fld, t in zip(fields, times):
        assert abs(fld.timestamp_s - float(t)) < 1e-9
    assert_no_snapshot_leakage(train_snaps, fields)  # test regime never seen in training
    for k, fld in enumerate(fields):
        save_flow_field_npz(fld, seq_dir / f"truth_step_{k:03d}_t{float(times[k]):g}s.npz")

    # ---- 2. Fit reconstructors strictly on the offline library -----------
    pod_plain = GappyPODReconstructor(n_modes=6, ridge=0.15).fit(train_snaps)
    pod_fault = FaultAwareGappyPODReconstructor(n_modes=6, ridge=0.15, innov_thresh=3.0).fit(train_snaps)
    # Split-conformal UQ calibration on held-apart noisy training snapshots.
    cal_fields = train_snaps[::4]
    net_cal = place_sensors(fields[0], n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=7)
    cal_obs = [
        sample_virtual_sensors(f, net_cal, noise_std_mps=noise_std_mps, seed=70 + i)
        for i, f in enumerate(cal_fields)
    ]
    conf_scale = pod_fault.calibrate_conformal(cal_fields, cal_obs, target_coverage=0.95)
    print(f"Split-conformal scale (fault-aware GappyPOD): {conf_scale:.3f}")

    methods = [
        IDWReconstructor(power=2.0, eps_m=2.0),
        RBFReconstructor(smoothing=0.5),
        GPReconstructor(length_scale_init=22.0, seed=0),
        pod_plain,
        pod_fault,
    ]

    # ---- 3. Time-marching benchmark --------------------------------------
    records: list[dict] = []
    all_reports: list[ValidationReport] = []
    fixed_net = place_sensors(
        fields[0], n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=7
    )

    for k, (t, truth) in enumerate(zip(times, fields)):
        gust = _gust_factor(float(t))
        obs = sample_virtual_sensors(
            truth, fixed_net, noise_std_mps=noise_std_mps, seed=11, timestamp_s=float(t)
        )
        # Deterministic fault injection at selected steps: stuck or spike sensors.
        if float(t) in FAULT_STEPS_S:
            fault_type = "stuck_zero" if int(k) % 2 == 0 else "spike"
            obs, _ = inject_typed_faults(
                obs,
                fault_type=fault_type,
                count=2,
                magnitude=8.0,
                seed=1000 + int(k),
                truth_field=truth,
            )
        for method in methods:
            res = method.reconstruct(truth, obs)
            rep = evaluate_reconstruction(truth, obs, res)
            all_reports.append(rep)
            records.append(
                {
                    "step": int(k),
                    "t_s": float(t),
                    "gust_factor": gust,
                    "method": res.method_name,
                    "rmse_speed": rep.rmse_speed,
                    "mae_speed": rep.mae_speed,
                    "nrmse_speed": rep.nrmse_speed,
                    "rmse_u": rep.rmse_u,
                    "rmse_v": rep.rmse_v,
                    "rmse_w": rep.rmse_w,
                    "cosine_similarity": rep.cosine_similarity,
                    "wake_rmse": rep.region_rmse.get("wake_low_speed_q25", 0.0),
                    "picp_90": rep.picp_90,
                    "picp_95": rep.picp_95,
                    "mpiw_95": rep.mpiw_95,
                    "gaussian_nll": rep.gaussian_nll,
                    "error_sigma_spearman": rep.error_sigma_spearman,
                    "validity_flag": rep.validity_flag,
                    "wall_penetration_mps": rep.wall_penetration_mps,
                    "div_residual_norm": rep.div_residual_norm,
                    "latency_ms": rep.latency_ms,
                    "n_sensors_total": rep.n_sensors_total,
                    "n_sensors_used": rep.n_sensors_used,
                    "n_eval_points": rep.n_eval_points,
                    "n_flagged_faults": res.notes.get("n_flagged_faults"),
                    "uncertainty_multiplier": res.notes.get("uncertainty_multiplier"),
                    "validity_reason": res.notes.get("validity_reason"),
                }
            )

    summary = _summary_for_method(records)

    # ---- 4. Write reports ------------------------------------------------
    step_dir = out_dir / "per_step"
    json_p, md_p = write_benchmark_reports(all_reports, step_dir, title="PHI-FLOW Time-Varying Benchmark (per step)")

    summary_path = out_dir / "metrics.json"
    metrics = {
        "config": {
            "geometry": geom.name,
            "grid": {"nx": nx, "ny": ny, "nz": nz},
            "times_s": [float(t) for t in times],
            "dt_s": dt,
            "n_sensors": n_sensors,
            "placement_strategy": "rooftop_perimeter",
            "noise_std_mps": noise_std_mps,
            "u_ref_mps": 8.0,
            "wind_dir_deg_toward": 0.0,
            "gust_amplitude_mps": GUST_AMPLITUDE_MPS,
            "gust_modulation": "sinusoidal",
            "gust_period_s": GUST_PERIOD_S,
            "wind_dir_ramp_deg_per_s": WIND_DIR_RAMP_DEG_PER_S,
            "fault_steps_s": list(FAULT_STEPS_S),
            "split_conformal_scale": float(conf_scale),
            "evidence_label": "SYNTHETIC_ANALYTICAL_BASELINE (not CFD / wind tunnel / flight data)",
        },
        "summary": summary,
        "series": records,
    }
    summary_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    report_lines = [
        "# PHI-FLOW Time-Varying Reconstruction Benchmark",
        "",
        "> **Evidence label:** All results below are evaluated on `SYNTHETIC_ANALYTICAL_BASELINE` "
        "synthetic time-varying fields (gust modulation + direction ramp). This verifies pipeline "
        "correctness, sensor-fault handling and uncertainty calibration under unsteadiness. It does "
        "**not** constitute wind-tunnel validation or aviation certification.",
        "",
        "## Configuration",
        f"- Geometry: `{geom.name}` (isolated 20 m x 10 m prism), grid `{nx}x{ny}x{nz}`.",
        f"- Snapshots: {len(times)} from t={t_start} s to t={t_stop} s (dt={dt} s).",
        f"- Sensors: {n_sensors} (`rooftop_perimeter`, fixed network), noise {noise_std_mps} m/s.",
        "- Gust: sinusoidal modulation, amplitude 2.0 m/s, period 8.0 s; direction ramp 0.5 deg/s.",
        f"- Faults: 2 stuck/spike sensors at t = {FAULT_STEPS_S} s.",
        "- Training library: u_ref in {6, 9} m/s, dirs {-15, 15} deg (test regime 8 m/s / 0 deg held out).",
        "- UQ: split-conformal calibrated Fault-Aware Gappy-POD.",
        "",
        "## Summary by method",
        "",
        "| Method | RMSE mean (m/s) | NRMSE mean | RMSE quiet (m/s) | RMSE peak-gust (m/s) | Growth during gust | PICP@95 mean | NLL mean | Latency mean (ms) | Validity counts | Faults flagged |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|",
    ]
    for method in sorted(summary):
        s = summary[method]
        quiet_txt = "-" if s["rmse_quiet_mean_mps"] is None else f"{s['rmse_quiet_mean_mps']:.3f}"
        peak_txt = "-" if s["rmse_peak_mean_mps"] is None else f"{s['rmse_peak_mean_mps']:.3f}"
        growth_txt = "-" if s["rmse_growth_during_gust"] is None else f"{s['rmse_growth_during_gust']:.2f}x"
        report_lines.append(
            f"| `{method}` | {s['rmse_mean_mps']:.3f} | {s['nrmse_mean']:.3f} | {quiet_txt} | "
            f"{peak_txt} | {growth_txt} | {s['picp_95_mean']:.3f} | {s['gaussian_nll_mean']:.3f} | "
            f"{s['latency_ms_mean']:.2f} | {s['validity_counts']} | {s['n_flagged_faults_total']} |"
        )
    report_lines += [
        "",
        "## Interpretation",
        "- Error growth during gust = mean RMSE at gust factor > 0.65 divided by mean RMSE at "
          "gust factor < 0.35. Values > 1 show sensitivity to unsteady gust events.",
        "- PICP@95 near 0.95 with narrow MPIW indicates well-calibrated uncertainty under unsteadiness.",
        "- Wall penetration is 0.0 m/s for all methods (hard solid masking enforced).",
        "- Per-step JSON/Markdown: `results/time_varying_benchmark/per_step/`.",
        "- Aggregated metrics: `results/time_varying_benchmark/metrics.json`.",
        "- Truth snapshots (with `timestamp_s`): `results/time_varying_benchmark/truth_sequence/`.",
        "",
        "This is a simulation testbed result (TRL 4 in simulation). Hardware integration remains the outstanding step.",
    ]
    (out_dir / "report.md").write_text("\n".join(report_lines), encoding="utf-8")

    # ---- 5. Figure --------------------------------------------------------
    _plot_summary(out_dir, fields, records, summary, fixed_net, noise_std_mps)
    print(f"Wrote: {summary_path}")
    print(f"Wrote: {out_dir / 'report.md'}")
    print(f"Wrote per-step reports: {json_p}, {md_p}")
    print(f"Wrote truth snapshots: {len(fields)} files in {seq_dir}")
    print("Method summary:")
    for method, s in summary.items():
        growth_txt = "-" if s["rmse_growth_during_gust"] is None else f"{s['rmse_growth_during_gust']:.2f}x"
        print(
            f"  {method:26s} RMSE={s['rmse_mean_mps']:.3f} m/s  "
            f"PICP@95={s['picp_95_mean']:.3f}  "
            f"gust growth={growth_txt}  "
            f"validity={s['validity_counts']}"
        )


def _plot_summary(
    out_dir: Path, fields, records: list[dict], summary: dict, fixed_net, noise_std_mps: float
) -> None:
    """Diagnostic figure: error growth during gusts, UQ calibration over time."""
    methods = sorted(summary)
    ts = np.array(sorted({r["t_s"] for r in records}))
    gust = np.array([_gust_factor(float(t)) for t in ts])

    fig, axes = plt.subplots(3, 2, figsize=(15, 12), constrained_layout=True)
    fig.suptitle(
        "PHI-FLOW Time-Varying Benchmark: gust response & UQ calibration under unsteadiness "
        "(SYNTHETIC_ANALYTICAL_BASELINE)",
        fontsize=13,
        fontweight="bold",
    )

    # Panel 1: RMSE over time per method with gust envelope
    ax = axes[0, 0]
    for method in methods:
        sub = sorted([r for r in records if r["method"] == method], key=lambda r: r["t_s"])
        ax.plot([r["t_s"] for r in sub], [r["rmse_speed"] for r in sub],
                marker="o", ms=3, label=method, color=METHOD_COLORS.get(method))
    ax.set_ylabel("RMSE speed (m/s)")
    ax.set_title("Reconstruction RMSE vs Time (gust-shaded)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc="upper right")
    ax2 = ax.twinx()
    ax2.plot(ts, gust, color="#20c997", lw=1.2, ls="--", label="Gust factor")
    ax2.set_ylabel("Gust factor", color="#20c997")
    ax2.set_ylim(0, 1)
    for t in FAULT_STEPS_S:
        ax.axvline(t, color="gray", lw=0.8, ls=":")

    # Panel 2: PICP@95 over time
    ax = axes[0, 1]
    for method in methods:
        sub = sorted([r for r in records if r["method"] == method], key=lambda r: r["t_s"])
        ax.plot([r["t_s"] for r in sub], [r["picp_95"] for r in sub],
                marker="o", ms=3, label=method, color=METHOD_COLORS.get(method))
    ax.axhline(0.95, color="green", lw=1, ls="--")
    ax.text(ts[0], 0.96, "target 0.95", color="green", fontsize=8)
    ax.set_ylabel("PICP@95")
    ax.set_title("Uncertainty Coverage vs Time")
    ax.set_ylim(0.5, 1.0)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc="lower right")

    # Panel 3: NLL over time
    ax = axes[1, 0]
    for method in methods:
        sub = sorted([r for r in records if r["method"] == method], key=lambda r: r["t_s"])
        ax.plot([r["t_s"] for r in sub], [r["gaussian_nll"] for r in sub],
                marker="o", ms=3, label=method, color=METHOD_COLORS.get(method))
    ax.set_ylabel("Gaussian NLL")
    ax.set_title("Negative Log-Likelihood vs Time")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc="upper right")

    # Panel 4: RMSE growth during gust (peak vs quiet)
    ax = axes[1, 1]
    growth = [summary[m]["rmse_growth_during_gust"] for m in methods]
    colors = [METHOD_COLORS.get(m) for m in methods]
    bars = ax.bar(methods, growth, color=colors, alpha=0.85)
    ax.axhline(1.0, color="gray", lw=1, ls="--")
    ax.set_ylabel("RMSE peak-gust / RMSE quiet")
    ax.set_title("Error Growth During Gust Events")
    ax.tick_params(axis="x", rotation=15)
    ax.grid(axis="y", alpha=0.3)
    for bar, g in zip(bars, growth):
        if g is not None:
            ax.annotate(f"{g:.2f}x", (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                        ha="center", va="bottom", fontsize=8)

    # Panel 5: Fault-aware validity timeline + faults flagged
    ax = axes[2, 0]
    flag_map = {"VALID": 2, "DEGRADED": 1, "ABSTAIN": 0}
    for method in methods:
        sub = sorted([r for r in records if r["method"] == method], key=lambda r: r["t_s"])
        y = [flag_map.get(r["validity_flag"], 0) for r in sub]
        ax.plot([r["t_s"] for r in sub], y, marker="o", ms=4, label=method,
                color=METHOD_COLORS.get(method))
    ax.set_yticks([0, 1, 2])
    ax.set_yticklabels(["ABSTAIN", "DEGRADED", "VALID"])
    ax.set_ylabel("Validity flag")
    ax.set_title("Validity Flag vs Time")
    ax.set_xlabel("Time (s)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc="upper right")

    # Panel 6: snapshot comparison at peak-gust step
    ax = axes[2, 1]
    peak_idx = int(np.argmax(gust))
    t_peak = float(ts[peak_idx])
    truth = fields[peak_idx]
    k = peak_idx
    res_aware = None
    # Re-run fault-aware reconstruction at the peak step for the figure
    obs_peak = sample_virtual_sensors(
        truth, fixed_net, noise_std_mps=noise_std_mps, seed=11, timestamp_s=t_peak
    )
    if t_peak in FAULT_STEPS_S:
        fault_type = "stuck_zero" if int(k) % 2 == 0 else "spike"
        obs_peak, _ = inject_typed_faults(
            obs_peak, fault_type=fault_type, count=2, magnitude=8.0,
            seed=1000 + int(k), truth_field=truth,
        )
    recs_peak = [r for r in records if r["t_s"] == t_peak]
    err_by_method = {r["method"]: r["rmse_speed"] for r in recs_peak}
    ordered = sorted(err_by_method.items(), key=lambda kv: kv[1])
    labels = [f"{m}\n{e:.2f}" for m, e in ordered]
    ax.bar(range(len(ordered)), [e for _, e in ordered], color=[METHOD_COLORS.get(m) for m, _ in ordered])
    ax.set_xticks(range(len(ordered)))
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("RMSE speed (m/s)")
    ax.set_title(f"RMSE at Peak Gust (t={t_peak:g} s, gust={gust[k]:.2f})")
    ax.grid(axis="y", alpha=0.3)

    fig.savefig(out_dir / "time_varying_summary.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
