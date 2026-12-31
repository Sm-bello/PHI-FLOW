"""Quantitative validation, region-wise diagnostics, and uncertainty calibration metrics."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

import numpy as np

from phi_flow.contracts import FlowField, ReconstructionResult, SensorObservation, ValidationReport


def _withheld_fluid_mask(truth: FlowField, obs: SensorObservation) -> np.ndarray:
    """Boolean mask of fluid cells strictly excluding active sensor grid nodes."""
    eval_mask = truth.fluid_mask.copy()
    if obs.network.grid_indices is not None:
        usable = obs.usable_mask
        for i, j, k in obs.network.grid_indices[usable]:
            eval_mask[int(i), int(j), int(k)] = False
    return eval_mask


def evaluate_reconstruction(
    truth: FlowField,
    obs: SensorObservation,
    result: ReconstructionResult,
) -> ValidationReport:
    """Evaluate a ReconstructionResult strictly on withheld fluid reference points."""
    eval_mask = _withheld_fluid_mask(truth, obs)
    n_eval = int(eval_mask.sum())
    if n_eval == 0:
        raise ValueError("No withheld fluid points available for evaluation.")

    ut, vt, wt = truth.u[eval_mask], truth.v[eval_mask], truth.w[eval_mask]
    uh, vh, wh = result.u_hat[eval_mask], result.v_hat[eval_mask], result.w_hat[eval_mask]
    su, sv, sw = result.sigma_u[eval_mask], result.sigma_v[eval_mask], result.sigma_w[eval_mask]

    err_u, err_v, err_w = uh - ut, vh - vt, wh - wt
    speed_true = np.sqrt(ut**2 + vt**2 + wt**2)
    speed_hat = np.sqrt(uh**2 + vh**2 + wh**2)
    err_speed = np.abs(speed_hat - speed_true)
    vec_err = np.sqrt(err_u**2 + err_v**2 + err_w**2)

    u_ref = max(truth.reference_speed, 1e-6)
    rmse_speed = float(np.sqrt(np.mean(vec_err**2)))
    mae_speed = float(np.mean(err_speed))
    nrmse_speed = float(rmse_speed / u_ref)
    rmse_u = float(np.sqrt(np.mean(err_u**2)))
    rmse_v = float(np.sqrt(np.mean(err_v**2)))
    rmse_w = float(np.sqrt(np.mean(err_w**2)))

    # Mean vector cosine similarity
    dot = ut * uh + vt * vh + wt * wh
    denom = np.maximum(speed_true * speed_hat, 1e-6)
    cos_sim = float(np.mean(np.clip(dot / denom, -1.0, 1.0)))

    # Region-wise RMSE so global averages cannot hide dangerous wake errors
    speed_grid = truth.speed
    fluid_speeds = speed_grid[truth.fluid_mask]
    q25 = float(np.percentile(fluid_speeds, 25))
    q75 = float(np.percentile(fluid_speeds, 75))
    vec_err_grid = np.sqrt(
        (result.u_hat - truth.u) ** 2 + (result.v_hat - truth.v) ** 2 + (result.w_hat - truth.w) ** 2
    )
    region_masks = {
        "wake_low_speed_q25": eval_mask & (speed_grid <= q25),
        "mid_shear_layer": eval_mask & (speed_grid > q25) & (speed_grid < q75),
        "freestream_high_q75": eval_mask & (speed_grid >= q75),
    }
    region_rmse = {
        k: float(np.sqrt(np.mean(vec_err_grid[m] ** 2))) if np.any(m) else 0.0
        for k, m in region_masks.items()
    }

    # Component-wise Gaussian uncertainty calibration across all 3 * n_eval scalar predictions
    abs_comp_err = np.concatenate([np.abs(err_u), np.abs(err_v), np.abs(err_w)])
    sig_comp = np.maximum(np.concatenate([su, sv, sw]), 1e-4)
    picp_90 = float(np.mean(abs_comp_err <= 1.6449 * sig_comp))
    picp_95 = float(np.mean(abs_comp_err <= 1.9600 * sig_comp))
    mpiw_90 = float(np.mean(2.0 * 1.6449 * sig_comp))
    mpiw_95 = float(np.mean(2.0 * 1.9600 * sig_comp))
    gaussian_nll = float(np.mean(0.5 * np.log(2.0 * np.pi * sig_comp**2) + 0.5 * (abs_comp_err / sig_comp) ** 2))

    # Rank correlation between predicted speed uncertainty and realized vector error
    from scipy.stats import spearmanr  # noqa: PLC0415

    sig_spd_eval = np.sqrt(su**2 + sv**2 + sw**2)
    corr = spearmanr(sig_spd_eval, vec_err).statistic
    spearman_val = float(corr) if np.isfinite(corr) else 0.0

    return ValidationReport(
        method_name=result.method_name,
        placement_strategy=obs.network.placement_strategy,
        fault_scenario=obs.fault_scenario,
        n_sensors_total=obs.network.n_sensors,
        n_sensors_used=result.n_sensors_used,
        n_eval_points=n_eval,
        rmse_speed=rmse_speed,
        mae_speed=mae_speed,
        nrmse_speed=nrmse_speed,
        rmse_u=rmse_u,
        rmse_v=rmse_v,
        rmse_w=rmse_w,
        cosine_similarity=cos_sim,
        region_rmse=region_rmse,
        div_residual_norm=result.div_residual_norm,
        wall_penetration_mps=result.wall_penetration_mps,
        picp_90=picp_90,
        picp_95=picp_95,
        mpiw_90=mpiw_90,
        mpiw_95=mpiw_95,
        gaussian_nll=gaussian_nll,
        error_sigma_spearman=spearman_val,
        latency_ms=result.latency_ms,
        validity_flag=result.validity_flag.value,
        provenance=truth.provenance.to_dict(),
    )


def write_benchmark_reports(
    reports: Sequence[ValidationReport],
    out_dir: str | Path,
    title: str = "PHI-FLOW Foundation Benchmark Report",
) -> tuple[Path, Path]:
    """Export validation reports as machine-readable JSON and human-readable Markdown."""
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)

    json_path = target / "metrics.json"
    json_path.write_text(json.dumps([r.to_dict() for r in reports], indent=2), encoding="utf-8")

    md_lines = [
        f"# {title}",
        "",
        "> **Evidence label:** Results evaluated on `SYNTHETIC_ANALYTICAL_BASELINE` (unless marked otherwise). "
        "This verifies pipeline correctness, sensor-fault handling, and uncertainty calibration — it does **not** "
        "constitute wind-tunnel validation or aviation certification.",
        "",
        "| Method | Placement | Fault Scenario | Sensors (used/tot) | RMSE (m/s) | NRMSE | Wake RMSE | Div Res | PICP@95 | NLL | Latency (ms) | Validity |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in reports:
        wake_rmse = r.region_rmse.get("wake_low_speed_q25", 0.0)
        md_lines.append(
            f"| `{r.method_name}` | `{r.placement_strategy}` | `{r.fault_scenario}` | "
            f"{r.n_sensors_used}/{r.n_sensors_total} | {r.rmse_speed:.3f} | {r.nrmse_speed:.3f} | "
            f"{wake_rmse:.3f} | {r.div_residual_norm:.3f} | {r.picp_95:.3f} | {r.gaussian_nll:.3f} | "
            f"{r.latency_ms:.2f} | `{r.validity_flag}` |"
        )
    md_lines.append("")
    md_path = target / "report.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    return json_path, md_path


def assert_no_snapshot_leakage(
    train_fields: Sequence[FlowField],
    test_fields: Sequence[FlowField],
    atol: float = 1e-8,
) -> None:
    """Hard leakage guard: raises AssertionError if any test snapshot matches a train snapshot."""
    for tr in train_fields:
        for te in test_fields:
            if tr.provenance.case_id == te.provenance.case_id:
                raise AssertionError(
                    f"Data leakage detected: case_id {tr.provenance.case_id!r} appears in both train and test!"
                )
            if tr.shape == te.shape:
                if (
                    np.allclose(tr.u, te.u, atol=atol)
                    and np.allclose(tr.v, te.v, atol=atol)
                    and np.allclose(tr.w, te.w, atol=atol)
                ):
                    raise AssertionError(
                        f"Data leakage detected: velocity field of {te.provenance.case_id!r} equals {tr.provenance.case_id!r}!"
                    )


def bootstrap_summary(
    values: Sequence[float] | np.ndarray,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict[str, float]:
    """Compute mean, median, p5/p95, and percentile bootstrap 95% CI of the mean."""
    arr = np.asarray(values, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return {"mean": float("nan"), "median": float("nan"), "p5": float("nan"), "p95": float("nan"), "ci95_low": float("nan"), "ci95_high": float("nan"), "n": 0}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, arr.size, size=(n_boot, arr.size))
    boot_means = np.mean(arr[idx], axis=1)
    lo, hi = np.percentile(boot_means, [2.5, 97.5])
    return {
        "n": int(arr.size),
        "mean": float(np.mean(arr)),
        "median": float(np.median(arr)),
        "std": float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0,
        "p5": float(np.percentile(arr, 5)),
        "p95": float(np.percentile(arr, 95)),
        "ci95_low": float(lo),
        "ci95_high": float(hi),
    }


def compute_reliability_diagram(
    truth: FlowField,
    obs: SensorObservation,
    result: ReconstructionResult,
    nominal_levels: Sequence[float] = (0.50, 0.80, 0.90, 0.95),
) -> list[dict[str, float]]:
    """Compute nominal vs empirical component-wise coverage across withheld fluid cells."""
    from scipy.stats import norm

    eval_mask = _withheld_fluid_mask(truth, obs)
    abs_err = np.concatenate(
        [
            np.abs(result.u_hat[eval_mask] - truth.u[eval_mask]),
            np.abs(result.v_hat[eval_mask] - truth.v[eval_mask]),
            np.abs(result.w_hat[eval_mask] - truth.w[eval_mask]),
        ]
    )
    sig = np.maximum(
        np.concatenate(
            [
                result.sigma_u[eval_mask],
                result.sigma_v[eval_mask],
                result.sigma_w[eval_mask],
            ]
        ),
        1e-4,
    )
    out = []
    for nom in nominal_levels:
        z = float(norm.ppf(0.5 + 0.5 * nom))
        emp = float(np.mean(abs_err <= z * sig))
        out.append({"nominal": float(nom), "empirical": emp, "z_score": z})
    return out


def compute_region_coverage(
    truth: FlowField,
    obs: SensorObservation,
    result: ReconstructionResult,
    nominal: float = 0.95,
) -> dict[str, float]:
    """Compute empirical component-wise coverage broken down by flow region."""
    from scipy.stats import norm

    z = float(norm.ppf(0.5 + 0.5 * nominal))
    eval_mask = _withheld_fluid_mask(truth, obs)
    speed_grid = truth.speed
    fluid_speeds = speed_grid[truth.fluid_mask]
    q25, q75 = float(np.percentile(fluid_speeds, 25)), float(np.percentile(fluid_speeds, 75))
    regions = {
        "wake_low_speed_q25": eval_mask & (speed_grid <= q25),
        "mid_shear_layer": eval_mask & (speed_grid > q25) & (speed_grid < q75),
        "freestream_high_q75": eval_mask & (speed_grid >= q75),
    }
    cov = {}
    for name, m in regions.items():
        if not np.any(m):
            cov[name] = float("nan")
            continue
        ae = np.concatenate(
            [
                np.abs(result.u_hat[m] - truth.u[m]),
                np.abs(result.v_hat[m] - truth.v[m]),
                np.abs(result.w_hat[m] - truth.w[m]),
            ]
        )
        sg = np.maximum(
            np.concatenate([result.sigma_u[m], result.sigma_v[m], result.sigma_w[m]]),
            1e-4,
        )
        cov[name] = float(np.mean(ae <= z * sg))
    return cov
