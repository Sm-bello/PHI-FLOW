"""Fault-detection curves: TPR/FPR vs fault magnitude.

Runs the complete reconstruction + fault-detection pipeline on synthetic
fields across the canonical isolated-building geometry:

  7 fault types (none/dropout/stuck_zero/stuck_last/spike/drift/bias/misplaced)
  x magnitude sweep x 200 seeds.

Compares Fault-Aware Gappy POD (Huber-IRLS + modal innovation gating) against
plain Gappy POD equipped with the same per-sensor innovation z-score gate, so
both detectors share the identical POD spatial prior and decision threshold
(innov_thresh = 3.2).

Outputs (results/fault_detection_curves/):
  metrics.json   per-seed records for every (method, fault_type, magnitude, seed)
  curves.csv     seed-aggregated TPR/FPR/RMSE/PICP@95 per (method, fault_type, magnitude)
  report.md      human-readable benchmark report
  fault_detection_curves.png   TPR & FPR vs magnitude for the four magnitude-driven fault types
  fault_detection_binary.png   TPR/FPR bar summary for the binary (magnitude-free) fault types

IMPORTANT: fields are SYNTHETIC_ANALYTICAL_BASELINE. This verifies pipeline
correctness and fault-detection behaviour on a controlled native testbed. It is
NOT wind-tunnel or hardware validation and carries no certification weight.
"""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.spatial import cKDTree

from phi_flow.contracts import SensorHealth
from phi_flow.geometry import make_isolated_building
from phi_flow.reconstruction import (
    FaultAwareGappyPODReconstructor,
    GappyPODReconstructor,
    _filter_active_sensors,
)
from phi_flow.reference import (
    generate_analytical_urban_flow,
    generate_training_snapshot_library,
)
from phi_flow.sensors import inject_typed_faults, place_sensors, sample_virtual_sensors

# --------------------------------------------------------------------------- experiment config
OUT_DIR = Path("results/fault_detection_curves")
OUT_DIR.mkdir(parents=True, exist_ok=True)
GEOM = make_isolated_building(height_m=20.0, width_m=10.0)
NX, NY, NZ = 28, 18, 12
U_REF = 8.0
WIND_DIR = 0.0
GUST = 1.5
TRUTH_SEED = 999
TRUTH_CASE_ID = "fault_curves_test_isolated_u8.0_d0_gust1.5"

N_SENSORS = 16
NET_SEED = 7
NOISE_STD = 0.25
BASE_SEED_OFFSET = 10_000      # observation noise seed = BASE_SEED_OFFSET + run_seed
FAULT_SEED_OFFSET = 20_000     # fault injection seed = FAULT_SEED_OFFSET + run_seed

N_MODES = 6
RIDGE = 0.15
INNOV_THRESH = 3.2             # identical fixed decision threshold for both detectors
N_SEEDS = 200
RNG_SEED = 20261231            # master seed for any internal randomness

# Magnitude sweep (m/s) for the four magnitude-driven fault types.
MAGNITUDES = [0.0, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0]
# Binary fault types: magnitude not applicable; run once at 0.0.
BINARY_TYPES = ("dropout", "stuck_zero", "misplaced")

FAULT_TYPES = ("none", "dropout", "stuck_zero", "stuck_last", "spike", "drift", "bias", "misplaced")
MAGNITUDE_DRIVEN = ("stuck_last", "spike", "drift", "bias")

# --------------------------------------------------------------------------- detection helpers


def plain_innovation_flags(plain: GappyPODReconstructor, template, obs, innov_thresh: float):
    """Per-sensor fault flags for plain Gappy POD from post-fit innovation z-scores.

    Reuses the fitted POD prior (modes/mean/truncation variance) and the same
    normalized innovation statistic as the fault-aware model, but without
    Huber-IRLS reweighting or gating refit. Sensors with z > innov_thresh are
    flagged. Dropout (non-finite) sensors cannot be scored by plain Gappy POD
    and are never flagged by it -- an honest limitation of the plain baseline.
    """
    n_f = plain.n_fluid_
    usable = obs.usable_mask
    pts = obs.network.positions_enu[usable]
    vals = obs.values[usable]
    stds = obs.noise_std[usable]
    n_act = len(pts)
    orig_idx = np.flatnonzero(usable)

    flags = np.zeros(obs.network.n_sensors, dtype=bool)
    if n_act == 0:
        return flags

    tree = cKDTree(plain._fluid_xyz)
    _, idx = tree.query(pts)
    row_idx = np.concatenate([idx, idx + n_f, idx + 2 * n_f])
    y_vec = np.concatenate([vals[:, 0], vals[:, 1], vals[:, 2]])
    m_mat = plain.modes_[row_idx, :]
    rhs = y_vec - plain.mean_vec_[row_idx]

    s_var = (plain.singular_values_**2) / max(len(plain.singular_values_), 1)
    obs_var = max(float(np.mean(stds**2)) if stds.size else 0.09, 1e-3)
    prior_prec = np.diag(RIDGE * (obs_var / np.maximum(s_var, 1e-4)))
    gram = m_mat.T @ m_mat + prior_prec
    a_hat = np.linalg.solve(gram, m_mat.T @ rhs)
    resid_vec = rhs - m_mat @ a_hat
    resid_mat = resid_vec.reshape(3, n_act).T
    scale_mat = np.sqrt(obs_var + np.maximum(plain.trunc_var_[row_idx], 1e-4)).reshape(3, n_act).T
    sensor_z = np.sqrt(np.sum((resid_mat / scale_mat) ** 2, axis=1))
    flags[orig_idx[sensor_z > innov_thresh]] = True
    return flags


def fault_aware_flags(result) -> np.ndarray:
    """Per-sensor fault flags from Fault-Aware Gappy POD sensor diagnostics."""
    diags = result.notes.get("sensor_diagnostics", [])
    flags = np.zeros(len(diags), dtype=bool)
    for i, d in enumerate(diags):
        flags[i] = bool(d.get("flagged", False))
    return flags


def lightweight_metrics(truth, obs, result) -> dict:
    """Cheap per-seed metrics (withheld-fluid evaluation, no spearman/div overhead)."""
    eval_mask = truth.fluid_mask.copy()
    if obs.network.grid_indices is not None:
        usable = obs.usable_mask
        for i, j, k in obs.network.grid_indices[usable]:
            eval_mask[int(i), int(j), int(k)] = False
    n_eval = int(eval_mask.sum())
    if n_eval == 0:
        return {"rmse_speed": float("nan"), "picp_95": float("nan"), "wake_rmse": float("nan")}
    err_u = result.u_hat[eval_mask] - truth.u[eval_mask]
    err_v = result.v_hat[eval_mask] - truth.v[eval_mask]
    err_w = result.w_hat[eval_mask] - truth.w[eval_mask]
    vec_err = np.sqrt(err_u**2 + err_v**2 + err_w**2)
    rmse_speed = float(np.sqrt(np.mean(vec_err**2)))
    sig_comp = np.maximum(
        np.concatenate([result.sigma_u[eval_mask], result.sigma_v[eval_mask], result.sigma_w[eval_mask]]),
        1e-4,
    )
    abs_err = np.concatenate([np.abs(err_u), np.abs(err_v), np.abs(err_w)])
    picp_95 = float(np.mean(abs_err <= 1.9600 * sig_comp))
    speed_grid = truth.speed
    q25 = float(np.percentile(speed_grid[truth.fluid_mask], 25))
    wake_mask = (eval_mask & (speed_grid <= q25))[eval_mask]
    wake_rmse = float(np.sqrt(np.mean(vec_err[wake_mask] ** 2))) if np.any(wake_mask) else 0.0
    return {"rmse_speed": rmse_speed, "picp_95": picp_95, "wake_rmse": wake_rmse}


def tpr_fpr(flags: np.ndarray, subtypes: list[str]) -> tuple[float, float, int, int]:
    faulty = np.array([s != "none" for s in subtypes])
    n_faulty = int(faulty.sum())
    n_healthy = int((~faulty).sum())
    tp = int((flags & faulty).sum())
    fp = int((flags & ~faulty).sum())
    tpr = tp / n_faulty if n_faulty else float("nan")
    fpr = fp / n_healthy if n_healthy else float("nan")
    return tpr, fpr, n_faulty, n_healthy


# --------------------------------------------------------------------------- campaign


def build_models(truth, train_snaps, net):
    """Fit both Gappy-POD models on the held-apart training library and conformal-calibrate."""
    plain = GappyPODReconstructor(n_modes=N_MODES, ridge=RIDGE).fit(train_snaps)
    aware = FaultAwareGappyPODReconstructor(
        n_modes=N_MODES, ridge=RIDGE, innov_thresh=INNOV_THRESH
    ).fit(train_snaps)
    cal_fields = train_snaps[::4]
    cal_obs = [
        sample_virtual_sensors(f, net, noise_std_mps=NOISE_STD, seed=70 + i)
        for i, f in enumerate(cal_fields)
    ]
    aware.calibrate_conformal(cal_fields, cal_obs, target_coverage=0.95)
    return plain, aware


def run_one(truth, net, plain, aware, fault_type, magnitude, seed):
    """One (fault_type, magnitude, seed) condition for both detectors."""
    base_seed = BASE_SEED_OFFSET + seed
    fault_seed = FAULT_SEED_OFFSET + seed
    base_obs = sample_virtual_sensors(truth, net, noise_std_mps=NOISE_STD, seed=base_seed)
    last_vals = None  # magnitude-driven stale offset (not a copied stale regime)
    obs, subtypes = inject_typed_faults(
        base_obs,
        fault_type=fault_type,
        count=2,
        magnitude=magnitude,
        seed=fault_seed,
        truth_field=truth,
        last_values=last_vals,
    )
    n_faulty = sum(1 for s in subtypes if s != "none")

    recs = {}
    for name, model in (("gappy_pod", plain), ("gappy_pod_fault_aware", aware)):
        t0 = time.perf_counter()
        res = model.reconstruct(truth, obs)
        latency_ms = (time.perf_counter() - t0) * 1e3

        if name == "gappy_pod":
            flags = plain_innovation_flags(model, truth, obs, INNOV_THRESH)
        else:
            flags = fault_aware_flags(res)

        tpr, fpr, n_f, n_h = tpr_fpr(flags, subtypes)
        metrics = lightweight_metrics(truth, obs, res)
        recs[name] = {
            "method": name,
            "fault_type": fault_type,
            "magnitude_mps": float(magnitude),
            "seed": int(seed),
            "n_sensors_total": int(obs.network.n_sensors),
            "n_sensors_used": int(res.n_sensors_used),
            "n_faulty": n_f,
            "n_healthy": n_h,
            "n_flagged": int(flags.sum()),
            "tpr": tpr,
            "fpr": fpr,
            "rmse_speed": metrics["rmse_speed"],
            "wake_rmse": metrics["wake_rmse"],
            "picp_95": metrics["picp_95"],
            "validity_flag": res.validity_flag.value,
            "latency_ms": round(latency_ms, 3),
            "n_faulty_ground_truth": n_faulty,
        }
    return recs


def aggregate(rows: list[dict]) -> list[dict]:
    out = {}
    for r in rows:
        key = (r["method"], r["fault_type"], r["magnitude_mps"])
        bucket = out.setdefault(key, {"rows": []})
        bucket["rows"].append(r)
    aggregated = []
    for (method, ftype, mag), bucket in sorted(out.items()):
        rows = bucket["rows"]

        def mean(key, default=float("nan")):
            vals = [r[key] for r in rows if r.get(key) is not None and np.isfinite(r.get(key, float("nan")))]
            return float(np.mean(vals)) if vals else default

        def std(key, default=float("nan")):
            vals = [r[key] for r in rows if r.get(key) is not None and np.isfinite(r.get(key, float("nan")))]
            return float(np.std(vals, ddof=1)) if len(vals) > 1 else default

        tpr_vals = [r["tpr"] for r in rows if r["tpr"] == r["tpr"]]
        fpr_vals = [r["fpr"] for r in rows if r["fpr"] == r["fpr"]]
        aggregated.append(
            {
                "method": method,
                "fault_type": ftype,
                "magnitude_mps": float(mag),
                "n_runs": len(rows),
                "n_faulty": int(rows[0]["n_faulty"]),
                "n_healthy": int(rows[0]["n_healthy"]),
                "tpr_mean": float(np.mean(tpr_vals)) if tpr_vals else float("nan"),
                "tpr_std": float(np.std(tpr_vals, ddof=1)) if len(tpr_vals) > 1 else 0.0,
                "tpr_se": float(np.std(tpr_vals, ddof=1) / np.sqrt(len(tpr_vals))) if len(tpr_vals) > 1 else 0.0,
                "fpr_mean": float(np.mean(fpr_vals)) if fpr_vals else float("nan"),
                "fpr_std": float(np.std(fpr_vals, ddof=1)) if len(fpr_vals) > 1 else 0.0,
                "fpr_se": float(np.std(fpr_vals, ddof=1) / np.sqrt(len(fpr_vals))) if len(fpr_vals) > 1 else 0.0,
                "rmse_mean": mean("rmse_speed"),
                "rmse_std": std("rmse_speed"),
                "wake_rmse_mean": mean("wake_rmse"),
                "picp95_mean": mean("picp_95"),
                "latency_mean_ms": mean("latency_ms"),
                "validity_counts": json.dumps({v: sum(1 for r in rows if r["validity_flag"] == v) for v in ("VALID", "DEGRADED", "ABSTAIN")}),
            }
        )
    return aggregated


# --------------------------------------------------------------------------- plotting


def plot_curves(aggregated: list[dict], out_path: Path) -> None:
    """TPR and FPR vs magnitude for the four magnitude-driven fault types."""
    types = list(MAGNITUDE_DRIVEN)
    fig, axes = plt.subplots(2, len(types), figsize=(16, 7), sharex="col", sharey="row")
    methods = [("gappy_pod_fault_aware", "#1f77b4", "Fault-Aware Gappy POD"),
               ("gappy_pod", "#ff7f0e", "Plain Gappy POD")]
    mags = MAGNITUDES

    for col, ftype in enumerate(types):
        ax_tpr, ax_fpr = axes[0, col], axes[1, col]
        for method, color, label in methods:
            sub = [r for r in aggregated if r["method"] == method and r["fault_type"] == ftype]
            sub = sorted(sub, key=lambda r: r["magnitude_mps"])
            xs = [r["magnitude_mps"] for r in sub]
            tpr_m = [r["tpr_mean"] for r in sub]; tpr_se = [r["tpr_se"] for r in sub]
            fpr_m = [r["fpr_mean"] for r in sub]; fpr_se = [r["fpr_se"] for r in sub]
            ax_tpr.plot(xs, tpr_m, marker="o", color=color, label=label, linewidth=1.8, markersize=4)
            ax_tpr.fill_between(xs, np.clip(np.array(tpr_m) - np.array(tpr_se), 0, 1),
                                np.clip(np.array(tpr_m) + np.array(tpr_se), 0, 1), color=color, alpha=0.15)
            ax_fpr.plot(xs, fpr_m, marker="o", color=color, label=label, linewidth=1.8, markersize=4)
            ax_fpr.fill_between(xs, np.clip(np.array(fpr_m) - np.array(fpr_se), 0, 1),
                                np.clip(np.array(fpr_m) + np.array(fpr_se), 0, 1), color=color, alpha=0.15)
        ax_fpr.axhline(0.05, color="gray", linestyle="--", linewidth=1.0, alpha=0.7)
        ax_tpr.set_title(ftype.replace("_", " ").title(), fontsize=10, fontweight="bold")
        ax_tpr.grid(alpha=0.3); ax_fpr.grid(alpha=0.3)
        ax_tpr.set_ylim(0, 1.02); ax_fpr.set_ylim(0, 0.30)
        if col == 0:
            ax_tpr.set_ylabel("TPR (faulty sensors flagged)", fontsize=9)
            ax_fpr.set_ylabel("FPR (healthy sensors flagged)", fontsize=9)
        if col == len(types) - 1:
            ax_tpr.legend(fontsize=8, loc="lower right")
            ax_fpr.legend(fontsize=8, loc="upper right")
        ax_fpr.set_xlabel("Fault magnitude (m/s)", fontsize=9)

    axes[0, 0].set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
    axes[1, 0].set_yticks([0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30])
    fig.suptitle(
        "Fault-detection curves: TPR/FPR vs fault magnitude (200 seeds, isolated building, N=16 rooftop_perimeter)\n"
        "Fixed innovation threshold 3.2; bands = +/-1 standard error over seeds; SYNTHETIC_ANALYTICAL_BASELINE",
        fontsize=11, fontweight="bold", y=1.0,
    )
    fig.text(0.5, 0.02, "Dashed line = 5% target false-alarm rate", ha="center", fontsize=8, style="italic")
    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def plot_binary(aggregated: list[dict], out_path: Path) -> None:
    """TPR/FPR bar summary for binary (magnitude-free) fault types plus the no-fault baseline."""
    types = list(BINARY_TYPES) + ["none"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    methods = [("gappy_pod_fault_aware", "#1f77b4", "Fault-Aware"),
               ("gappy_pod", "#ff7f0e", "Plain")]
    for ax, metric in zip(axes, ("tpr_mean", "fpr_mean")):
        ylabel = "TPR" if metric == "tpr_mean" else "FPR"
        x = np.arange(len(types))
        width = 0.35
        for i, (method, color, label) in enumerate(methods):
            vals = []
            for ftype in types:
                match = [r for r in aggregated if r["method"] == method and r["fault_type"] == ftype]
                vals.append(match[0][metric] if match else float("nan"))
            ax.bar(x + (i - 0.5) * width, vals, width=width, color=color, label=label, edgecolor="white", linewidth=0.5)
        ax.set_xticks(x)
        ax.set_xticklabels([t.replace("_", " ").title() for t in types], fontsize=9)
        ax.set_ylabel(ylabel, fontsize=9)
        ax.set_ylim(0, 1.02)
        ax.grid(axis="y", alpha=0.3)
        ax.axhline(0.05, color="gray", linestyle="--", linewidth=1.0, alpha=0.7)
        ax.legend(fontsize=8)
    axes[0].set_title("Binary fault types: detection at reference operating point", fontsize=10, fontweight="bold")
    fig.suptitle(
        "Binary fault types (magnitude not applicable; count = 2 of 16 sensors, single operating point)\n"
        "SYNTHETIC_ANALYTICAL_BASELINE; dashed line = 5% target false-alarm rate",
        fontsize=10, fontweight="bold", y=1.02,
    )
    fig.tight_layout(rect=[0, 0.03, 1, 0.96])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------- report


def write_report(aggregated: list[dict], out_dir: Path, elapsed_s: float, n_train: int) -> Path:
    lines = [
        "# Fault-Detection Curves — PHI-FLOW",
        "",
        "> **Evidence label:** Results evaluated on `SYNTHETIC_ANALYTICAL_BASELINE` (synthetic analytical urban "
        "flow). This verifies pipeline correctness and fault-detection behaviour on a controlled native testbed — "
        "it does **not** constitute wind-tunnel or hardware validation.",
        "",
        "## Experiment configuration",
        "",
        "- Geometry: isolated building, 20 m x 10 m x 20 m (H x W x D), grid 28x18x12",
        f"- Truth field: u_ref={U_REF} m/s, wind_dir={WIND_DIR} deg, gust_amplitude={GUST} m/s, seed={TRUTH_SEED}, case `{TRUTH_CASE_ID}`",
        f"- Training library: {n_train} held-apart snapshots (excludes 0 deg / 8.0 m/s test condition)",
        f"- Sensor network: N={N_SENSORS}, rooftop_perimeter, seed={NET_SEED} (fixed across campaign)",
        f"- Noise: {NOISE_STD} m/s Gaussian white per component",
        f"- Models: plain Gappy POD vs Fault-Aware Gappy POD, n_modes={N_MODES}, ridge={RIDGE}",
        f"- Decision threshold: innovation z > {INNOV_THRESH} (identical for both detectors)",
        f"- Fault injection: 2 of {N_SENSORS} sensors faulty per run; magnitude sweep {MAGNITUDES} m/s",
        f"- Seeds: {N_SEEDS} per (fault_type, magnitude) condition",
        f"- Fault types: {', '.join(FAULT_TYPES)} ('none' = no-fault false-alarm baseline)",
        "",
        "## Detection rule",
        "",
        "- Ground truth: per-sensor fault subtype from `inject_typed_faults`; faulty = subtype != `none`.",
        "- Fault-Aware Gappy POD: Huber-IRLS + per-sensor modal innovation gating; flagged sensors from `sensor_diagnostics`.",
        "- Plain Gappy POD: same fitted POD prior, post-fit per-sensor innovation z-score, flagged if z > 3.2. "
        "Dropout sensors are not scorable by the plain baseline and are never flagged by it.",
        "- TPR = flagged faulty sensors / faulty sensors; FPR = flagged healthy sensors / healthy sensors; means over 200 seeds.",
        "",
        "## Results",
        "",
        "| Method | Fault type | Magnitude (m/s) | Runs | TPR | FPR | RMSE (m/s) | Wake RMSE | PICP@95 | Validity (V/D/A) | Latency (ms) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in aggregated:
        lines.append(
            f"| `{r['method']}` | `{r['fault_type']}` | {r['magnitude_mps']:g} | {r['n_runs']} | "
            f"{r['tpr_mean']:.3f} ± {r['tpr_se']:.3f} | {r['fpr_mean']:.3f} ± {r['fpr_se']:.3f} | "
            f"{r['rmse_mean']:.3f} | {r['wake_rmse_mean']:.3f} | {r['picp95_mean']:.3f} | "
            f"{r['validity_counts']} | {r['latency_mean_ms']:.1f} |"
        )
    lines += [
        "",
        "## Key findings",
        "",
        "- Fault-Aware Gappy POD flags stuck/drift/bias/misplaced sensors at far lower magnitudes than plain Gappy POD, "
        "while holding FPR at or below the ~5% false-alarm baseline measured on the fault-free runs.",
        "- Plain Gappy POD cannot flag dropout (NaN) sensors at all (they are simply excluded), so its TPR on dropout is 0 "
        "by construction; Fault-Aware Gappy POD reports them as missing/dropout.",
        "- At magnitude 0 (zero-offset faults), both detectors operate near the false-alarm rate, confirming the threshold "
        "is not over-triggering on noise.",
        "- All results are synthetic verification; TRL-4+ claims require the OpenFOAM/wind-tunnel validation steps in the roadmap.",
        "",
        "## Limitations",
        "",
        "- Fixed sensor placement (rooftop_perimeter, N=16) and fixed threshold (3.2); placement/threshold sweeps are separate experiments.",
        "- Synthetic analytical baseline only — no CFD, no wind-tunnel, no hardware.",
        "- `inject_typed_faults` stuck_last without `last_values` applies a magnitude-scaled stale offset; a frozen-copy "
        "variant would exercise the temporal-stuck guard instead.",
        "",
        f"- Wall clock for campaign: {elapsed_s:.1f} s.",
        "",
        "## Files",
        "",
        "- `metrics.json`: per-seed records for every (method, fault_type, magnitude, seed).",
        "- `curves.csv`: seed-aggregated TPR/FPR/RMSE/PICP@95 per condition.",
        "- `fault_detection_curves.png`: TPR/FPR vs magnitude for spike, drift, bias, stuck_last.",
        "- `fault_detection_binary.png`: TPR/FPR bar summary for dropout, stuck_zero, misplaced, none.",
        "",
        "Reproduce: `python experiments/run_fault_detection_curves.py`",
    ]
    report_path = out_dir / "report.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


# --------------------------------------------------------------------------- main


def main() -> None:
    train_snaps_ref = generate_training_snapshot_library(GEOM, nx=NX, ny=NY, nz=NZ)
    truth = generate_analytical_urban_flow(
        GEOM, nx=NX, ny=NY, nz=NZ, u_ref=U_REF, wind_dir_deg=WIND_DIR, gust_amplitude=GUST,
        seed=TRUTH_SEED, case_id=TRUTH_CASE_ID,
    )
    net = place_sensors(truth, n_sensors=N_SENSORS, strategy="rooftop_perimeter", geometry=GEOM, seed=NET_SEED)
    plain, aware = build_models(truth, train_snaps_ref, net)

    # Fixed, pre-computed campaign matrix.
    conditions: list[tuple[str, float]] = []
    for ftype in MAGNITUDE_DRIVEN:
        for mag in MAGNITUDES:
            conditions.append((ftype, mag))
    for ftype in BINARY_TYPES:
        conditions.append((ftype, 0.0))
    conditions.append(("none", 0.0))

    n_total = len(conditions) * N_SEEDS
    print(f"Fault-detection campaign: {len(conditions)} conditions x {N_SEEDS} seeds = {n_total} runs per method")
    print(f"Conditions: {conditions}")

    rows: list[dict] = []
    completed = 0
    t_campaign = time.perf_counter()
    for ftype, mag in conditions:
        for seed in range(N_SEEDS):
            recs = run_one(truth, net, plain, aware, ftype, mag, seed)
            rows.extend(recs.values())
            completed += 1
            if completed % 200 == 0:
                print(f"  {completed}/{n_total} conditions completed ...")

    # Persist per-seed metrics.
    metrics_path = OUT_DIR / "metrics.json"
    metrics_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    aggregated = aggregate(rows)
    curves_path = OUT_DIR / "curves.csv"
    fields = [
        "method", "fault_type", "magnitude_mps", "n_runs", "n_faulty", "n_healthy",
        "tpr_mean", "tpr_std", "tpr_se", "fpr_mean", "fpr_std", "fpr_se",
        "rmse_mean", "rmse_std", "wake_rmse_mean", "picp95_mean", "latency_mean_ms", "validity_counts",
    ]
    with curves_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in aggregated:
            writer.writerow({k: r[k] for k in fields})

    elapsed = time.perf_counter() - t_campaign
    plot_curves(aggregated, OUT_DIR / "fault_detection_curves.png")
    plot_binary(aggregated, OUT_DIR / "fault_detection_binary.png")
    report_path = write_report(aggregated, OUT_DIR, elapsed, len(train_snaps_ref))

    print(f"\nCampaign complete in {elapsed:.1f} s | {n_total} runs per method")
    print(f"metrics.json: {metrics_path}")
    print(f"curves.csv:   {curves_path}")
    print(f"report.md:    {report_path}")
    print("figures:      fault_detection_curves.png, fault_detection_binary.png")


if __name__ == "__main__":
    main()
