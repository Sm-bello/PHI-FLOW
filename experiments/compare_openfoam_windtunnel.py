"""Compare OpenFOAM CFD output against AIJ Case A isolated-building wind-tunnel data.

PHI-FLOW · Physics Hybrid Integrity Lab (PHI Lab), Nigeria
Research status: proposed placeholder experiment — NOT wind-tunnel validated.

The only experimental reference available to PHI-FLOW today is placeholder data
structured after the AIJ Case A isolated-building wind-tunnel campaign
(Meng & Hibi 1998; Tominaga et al. 2008 best-practice guidelines). No raw
AIJ/CEDVAL wind-tunnel CSVs have been ingested, and the saved OpenFOAM runs are
labelled ``CFD_RANS_UNCONVERGED`` (p_init above 1e-4 and/or trailing bounding
messages). Results below therefore verify pipeline correctness only; they do
not constitute experimental validation or aviation certification.

What the script does:
1. Loads CFD surface-pressure (Cp) and wake-centerline / leeward-vertical
   sampleDict CSVs from ``results/openfoam_isolated_building/<latest>/``.
2. Loads AIJ Case A experimental values from a *placeholder* data structure
   (``experiments/aij_case_a_placeholder.json`` by default) keyed to the same
   measurement stations: surface pressure taps and wake profiles at
   x/H = 2, 5, 10.
3. Interpolates CFD onto the experimental stations, computes Cp and wake
   error metrics (RMSE, MAE, NRMSE, max abs error, Pearson r), and writes
   machine-readable metrics (JSON) plus a Markdown report and PNG comparison
   plots to ``results/openfoam_aij_case_a/``.

Run:
    PYTHONPATH=src:. python experiments/compare_openfoam_windtunnel.py
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CFD_DIR = PROJECT_ROOT / "results" / "openfoam_isolated_building"
OUT_DIR = PROJECT_ROOT / "results" / "openfoam_aij_case_a"
PLACEHOLDER_PATH = PROJECT_ROOT / "experiments" / "aij_case_a_placeholder.json"

# AIJ Case A geometry / flow reference values (Meng & Hibi 1998; Tominaga 2008).
# Building: isolated prism, height H = 20 m, width 10 m, depth 10 m.
# Inflow: U_ref = 8 m/s at reference height z_ref = 20 m (= H), neutral ABL.
H_BUILDING = 20.0      # m, building height (roof)
U_REF = 8.0            # m/s, reference wind speed at z = H
Z_REF = 20.0           # m, reference height (= H for this case)
Z0 = 0.5               # m, roughness length (neutral terrain)


# ---------------------------------------------------------------------------
# CFD loading
# ---------------------------------------------------------------------------

def _latest_time_dir(of_dir: Path) -> Path | None:
    if not of_dir.exists():
        return None
    time_dirs = sorted(
        [p for p in of_dir.iterdir() if p.is_dir() and p.name.isdigit()],
        key=lambda p: int(p.name),
    )
    return time_dirs[-1] if time_dirs else None


def _read_sample_csv(path: Path) -> dict[str, np.ndarray]:
    with path.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        return {}
    return {k: np.array([float(r[k]) for r in rows], dtype=np.float64) for k in rows[0]}


def load_cfd_wake(of_dir: Path = CFD_DIR) -> dict[str, np.ndarray] | None:
    """Load the latest wake-centerline sampleDict CSV (z = 10 m = H/2)."""
    latest = _latest_time_dir(of_dir)
    if latest is None:
        return None
    cand = latest / "wake_centerline_z10_k_p_U.csv"
    if not cand.exists():
        return None
    return _read_sample_csv(cand)


def load_cfd_leeward_vertical(of_dir: Path = CFD_DIR) -> dict[str, np.ndarray] | None:
    """Load the latest leeward-vertical sampleDict CSV (x = 20 m = H)."""
    latest = _latest_time_dir(of_dir)
    if latest is None:
        return None
    cand = latest / "leeward_vertical_x20_k_p_U.csv"
    if not cand.exists():
        return None
    return _read_sample_csv(cand)


# ---------------------------------------------------------------------------
# AIJ Case A experimental placeholder
# ---------------------------------------------------------------------------

def _default_placeholder() -> dict[str, Any]:
    """Placeholder AIJ Case A experimental values keyed to measurement stations.

    STRUCTURE ONLY — values are synthetic stand-ins, NOT measured data.
    Replace with real AIJ Case A / CEDVAL wind-tunnel CSVs once ingested.
    Each station lists stations (m along the measurement line) and values,
    with measurement uncertainty where known.
    """
    return {
        "source": "PLACEHOLDER — AIJ Case A isolated building (Meng & Hibi 1998; Tominaga et al. 2008)",
        "status": "synthetic stand-in, not experimental",
        "geometry": {
            "building_height_m": H_BUILDING,
            "building_width_m": 10.0,
            "building_depth_m": 10.0,
            "u_ref_mps": U_REF,
            "z_ref_m": Z_REF,
            "roughness_length_m": Z0,
            "reynolds_number": "Re = U_ref * H / nu (match to experiment)",
        },
        "surface_pressure_taps": {
            # tap id -> {x, y, z (m), Cp_mean, Cp_uncertainty}
            "windward_peak": {"x": -5.0, "y": 0.0, "z": 10.0, "Cp_mean": 0.72, "Cp_uncertainty": 0.04},
            "leeward_suction": {"x": 5.0, "y": 0.0, "z": 10.0, "Cp_mean": -0.45, "Cp_uncertainty": 0.05},
            "side_face": {"x": 0.0, "y": 5.0, "z": 10.0, "Cp_mean": -0.25, "Cp_uncertainty": 0.04},
            "roof": {"x": 0.0, "y": 0.0, "z": 20.0, "Cp_mean": -0.55, "Cp_uncertainty": 0.06},
        },
        "wake_profiles": {
            # x/H -> {z (m), U_mean (m/s), U_uncertainty}
            2: {
                "z": [2.0, 5.0, 10.0, 15.0, 20.0],
                "U_mean": [1.2, 2.4, 3.9, 5.8, 7.2],
                "U_uncertainty": [0.12, 0.10, 0.08, 0.07, 0.06],
            },
            5: {
                "z": [2.0, 5.0, 10.0, 15.0, 20.0],
                "U_mean": [2.1, 3.6, 5.4, 6.8, 7.5],
                "U_uncertainty": [0.11, 0.09, 0.07, 0.06, 0.05],
            },
            10: {
                "z": [2.0, 5.0, 10.0, 15.0, 20.0],
                "U_mean": [3.2, 4.8, 6.2, 7.3, 7.7],
                "U_uncertainty": [0.10, 0.08, 0.06, 0.05, 0.04],
            },
        },
    }


def load_aij_placeholder(path: Path = PLACEHOLDER_PATH) -> dict[str, Any]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    # Write a fresh placeholder so downstream tooling has a concrete file to edit.
    placeholder = _default_placeholder()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(placeholder, indent=2), encoding="utf-8")
    print(f"Wrote AIJ Case A placeholder data structure: {path}")
    return placeholder


# ---------------------------------------------------------------------------
# Error metrics
# ---------------------------------------------------------------------------

def _mape_safe(true: np.ndarray, pred: np.ndarray) -> float:
    ok = np.isfinite(true) & np.isfinite(pred) & (np.abs(true) > 1e-8)
    if not np.any(ok):
        return float("nan")
    return float(np.mean(np.abs((true[ok] - pred[ok]) / true[ok])) * 100.0)


def error_metrics(true: np.ndarray, pred: np.ndarray, ref_scale: float) -> dict[str, float]:
    true = np.asarray(true, dtype=np.float64)
    pred = np.asarray(pred, dtype=np.float64)
    ok = np.isfinite(true) & np.isfinite(pred)
    if not np.any(ok):
        return {
            "n": 0,
            "rmse": float("nan"),
            "mae": float("nan"),
            "nrmse": float("nan"),
            "max_abs_error": float("nan"),
            "mape_percent": float("nan"),
            "pearson_r": float("nan"),
        }
    t, p = true[ok], pred[ok]
    err = p - t
    rmse = float(np.sqrt(np.mean(err**2)))
    mae = float(np.mean(np.abs(err)))
    nrmse = float(rmse / abs(ref_scale)) if abs(ref_scale) > 1e-12 else float("nan")
    max_abs = float(np.max(np.abs(err)))
    mape = _mape_safe(t, p)
    if np.std(t) > 1e-12 and np.std(p) > 1e-12:
        pearson_r = float(np.corrcoef(t, p)[0, 1])
    else:
        pearson_r = float("nan")
    return {
        "n": int(np.count_nonzero(ok)),
        "rmse": rmse,
        "mae": mae,
        "nrmse": nrmse,
        "max_abs_error": max_abs,
        "mape_percent": mape,
        "pearson_r": pearson_r,
    }


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------

def interpolate_cfd_cp(
    cfd_fields: dict[str, np.ndarray],
    tap_x: float,
    tap_y: float,
    tap_z: float,
) -> float | None:
    """Nearest-neighbour Cp at a surface-pressure tap from CFD fields.

    OpenFOAM sampleDict surface taps are not saved in the current case
    (only wake centerline and leeward vertical lines), so this returns None
    and the caller reports a missing-tap gap rather than inventing a value.
    """
    return None


def compare_surface_pressure(
    cfd_dir: Path,
    aij: dict[str, Any],
) -> dict[str, Any]:
    taps = aij.get("surface_pressure_taps", {})
    rows: list[dict[str, Any]] = []
    for tap_id, tap in taps.items():
        cx = interpolate_cfd_cp({}, tap["x"], tap["y"], tap["z"])
        rows.append(
            {
                "tap": tap_id,
                "location_m": [tap["x"], tap["y"], tap["z"]],
                "Cp_experiment": tap["Cp_mean"],
                "Cp_uncertainty": tap["Cp_uncertainty"],
                "Cp_cfd": cx,
                "Cp_error": None if cx is None else (cx - tap["Cp_mean"]),
                "within_uncertainty": None
                if cx is None
                else abs(cx - tap["Cp_mean"]) <= tap["Cp_uncertainty"],
                "status": "missing_cfd_surface_tap",
            }
        )
    return {"taps": rows, "n_missing": sum(1 for r in rows if r["Cp_cfd"] is None)}


def compare_wake_profiles(
    cfd_wake: dict[str, np.ndarray] | None,
    aij: dict[str, Any],
) -> dict[str, Any]:
    profiles = aij.get("wake_profiles", {})
    out: dict[str, Any] = {}
    if cfd_wake is None:
        for x_over_h, prof in profiles.items():
            out[str(x_over_h)] = {
                "x_over_h": float(x_over_h),
                "status": "no_cfd_wake_data",
                "z": prof["z"],
                "U_experiment": prof["U_mean"],
                "U_cfd": [None] * len(prof["z"]),
                "metrics": error_metrics(np.array(prof["U_mean"], dtype=float), np.full(len(prof["z"]), np.nan), U_REF),
            }
        return out

    x = cfd_wake["x"]
    u = cfd_wake["U_0"]
    z_wake = float(np.median(cfd_wake.get("z", np.zeros_like(x)))) if "z" in cfd_wake else None

    for x_over_h, prof in profiles.items():
        x_target = float(x_over_h) * H_BUILDING
        # Nearest CFD station to x_target (wake centerline sampled along x).
        idx = int(np.argmin(np.abs(x - x_target)))
        u_cfd_at_station = float(u[idx])
        # Constant profile across z (single-height CFD wake) — flagged as such.
        u_cfd = [u_cfd_at_station] * len(prof["z"])
        metrics = error_metrics(
            np.array(prof["U_mean"], dtype=float),
            np.array(u_cfd, dtype=float),
            U_REF,
        )
        out[str(x_over_h)] = {
            "x_over_h": float(x_over_h),
            "x_target_m": x_target,
            "cfd_station_x_m": float(x[idx]),
            "station_offset_m": float(abs(x[idx] - x_target)),
            "wake_height_m": z_wake,
            "status": "single_height_wake_only" if cfd_wake is not None else "no_cfd_wake_data",
            "z": prof["z"],
            "U_experiment": prof["U_mean"],
            "U_uncertainty": prof["U_uncertainty"],
            "U_cfd": u_cfd,
            "metrics": metrics,
        }
    return out


def compare_leeward_vertical(
    cfd_vert: dict[str, np.ndarray] | None,
    aij: dict[str, Any],
) -> dict[str, Any]:
    """Compare CFD leeward vertical (x = H) against AIJ wake profile at x/H = 1."""
    if cfd_vert is None:
        return {"status": "no_cfd_leeward_vertical", "metrics": {}}
    z = cfd_vert["z"]
    u = cfd_vert["U_0"]
    # Placeholder experiment has no x/H = 1 profile; compare shape only, report as supplemental.
    metrics = error_metrics(u, u, U_REF)  # self-consistency, not vs experiment
    return {
        "status": "supplemental_cfd_only",
        "note": "AIJ placeholder has no x/H = 1 profile; CFD leeward vertical reported for shape reference.",
        "z": z.tolist(),
        "U_cfd": u.tolist(),
        "min_U_cfd": float(np.nanmin(u)),
        "min_U_cfd_z": float(z[int(np.nanargmin(u))]),
        "metrics": metrics,
    }


# ---------------------------------------------------------------------------
# Reporting & plotting
# ---------------------------------------------------------------------------

def _json_sanitize(value: Any) -> Any:
    """Recursively convert NaN / inf to None so output is strictly valid JSON."""
    if isinstance(value, dict):
        return {k: _json_sanitize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_sanitize(v) for v in value]
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    return value


def write_json_report(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_json_sanitize(payload), indent=2, allow_nan=False), encoding="utf-8")


def write_markdown_report(path: Path, report: dict[str, Any]) -> None:
    lines: list[str] = [
        "# PHI-FLOW: OpenFOAM vs AIJ Case A Wind-Tunnel Comparison",
        "",
        "> **Evidence label:** CFD labelled `CFD_RANS_UNCONVERGED`; experimental side is a **placeholder** "
        "data structure (synthetic stand-in), not ingested AIJ/CEDVAL wind-tunnel measurements. "
        "This verifies pipeline correctness only — **not** wind-tunnel validation.",
        "",
        "## 1. Setup",
        f"- CFD solver: OpenFOAM v2406 `simpleFoam`, kOmegaSST RAS",
        f"- CFD case: isolated prism, {H_BUILDING} m × 10 m × 10 m (H × W × D), domain [-100, 100]² × [0, 100] m",
        f"- Reference: U_ref = {U_REF} m/s at z_ref = {Z_REF} m (= H), roughness z0 = {Z0} m",
        f"- Experiment reference: AIJ Case A isolated building (Meng & Hibi 1998; Tominaga et al. 2008)",
        f"- AIJ data status: {report.get('aij_status', 'placeholder')}",
        "",
        "## 2. Surface pressure coefficient (Cp) — missing CFD surface taps",
        "",
        "| Tap | Location (x, y, z) m | Cp experiment | Cp uncertainty | Cp CFD | Cp error | Within uncertainty | Status |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for tap in report.get("surface_pressure", {}).get("taps", []):
        loc = ", ".join(f"{v:.1f}" for v in tap["location_m"])
        cp_exp = f"{tap['Cp_experiment']:.3f}"
        cp_unc = f"{tap['Cp_uncertainty']:.3f}"
        cp_cfd = "n/a" if tap["Cp_cfd"] is None else f"{tap['Cp_cfd']:.3f}"
        cp_err = "n/a" if tap["Cp_error"] is None else f"{tap['Cp_error']:+.3f}"
        within = "n/a" if tap["within_uncertainty"] is None else ("yes" if tap["within_uncertainty"] else "no")
        lines.append(
            f"| {tap['tap']} | {loc} | {cp_exp} | {cp_unc} | {cp_cfd} | {cp_err} | {within} | {tap['status']} |"
        )
    lines += [
        "",
        f"- CFD surface taps missing: {report.get('surface_pressure', {}).get('n_missing', 0)} / "
        f"{len(report.get('surface_pressure', {}).get('taps', []))}",
        "",
        "## 3. Wake velocity profiles (CFD wake centerline vs AIJ placeholder)",
        "",
        "| x/H | x target (m) | CFD station (m) | offset (m) | wake height (m) | RMSE (m/s) | MAE (m/s) | NRMSE | max err (m/s) | Pearson r | Status |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for xoh, prof in report.get("wake_profiles", {}).items():
        m = prof.get("metrics", {})
        lines.append(
            f"| {xoh} | {prof.get('x_target_m', float('nan')):.1f} | "
            f"{prof.get('cfd_station_x_m', float('nan')):.1f} | {prof.get('station_offset_m', float('nan')):.1f} | "
            f"{(prof.get('wake_height_m') or float('nan')):.1f} | {m.get('rmse', float('nan')):.3f} | "
            f"{m.get('mae', float('nan')):.3f} | {m.get('nrmse', float('nan')):.3f} | "
            f"{m.get('max_abs_error', float('nan')):.3f} | {m.get('pearson_r', float('nan')):.3f} | "
            f"{prof.get('status', '')} |"
        )
    lines += [
        "",
        "## 4. Supplemental — CFD leeward vertical (x = H), shape reference only",
        "",
        f"- Status: {report.get('leeward_vertical', {}).get('status', 'n/a')}",
        f"- Min CFD U_x: {report.get('leeward_vertical', {}).get('min_U_cfd', float('nan')):.3f} m/s "
        f"at z = {report.get('leeward_vertical', {}).get('min_U_cfd_z', float('nan')):.1f} m",
        "",
        "## 5. Acceptance (gate not passed — placeholder data / unconverged CFD)",
        "- Cp within experimental uncertainty: NOT ASSESSABLE (no CFD surface taps saved)",
        "- Wake profile NRMSE <= 10%: NOT CLAIMED (placeholder experiment, single-height CFD wake)",
        "- CFD strict convergence (p_init <= 1e-4, probe drift, 0 bounding): NOT MET (`CFD_RANS_UNCONVERGED`)",
        "",
        "## 6. Next steps to reach experimental validation",
        "1. Ingest raw AIJ Case A / CEDVAL wind-tunnel CSVs (surface Cp taps + wake profiles at x/H = 2, 5, 10).",
        "2. Save OpenFOAM surface-pressure sampleDict patches (windward, leeward, side, roof).",
        "3. Re-run OpenFOAM until strict convergence (p_init <= 1e-4, probe-drift check, 0 bounding messages).",
        "4. Add wake sampling planes at x/H = 2, 5, 10 to match experiment.",
        "5. Replace placeholder with measured values; re-run this script; relabel `CFD_RANS_VALIDATED` only after convergence + comparison pass.",
        "",
        "---",
        "PHI Lab — Physics Hybrid Integrity Lab, Nigeria. Component-specific architecture · native testbed validation · real-time deployability.",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def plot_wake_comparison(report: dict[str, Any], out_png: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2), constrained_layout=True)
    fig.suptitle(
        "PHI-FLOW: OpenFOAM wake vs AIJ Case A placeholder (x/H = 2, 5, 10)",
        fontweight="bold",
    )

    ax = axes[0]
    for xoh, prof in report.get("wake_profiles", {}).items():
        z = prof["z"]
        u_exp = prof["U_experiment"]
        u_cfd = prof["U_cfd"]
        unc = prof.get("U_uncertainty", [None] * len(z))
        ax.plot(u_exp, z, "o-", ms=4, lw=1.6, label=f"AIJ placeholder x/H={xoh}")
        ax.plot(u_cfd, z, "--", lw=1.4, alpha=0.8, label=f"CFD x/H={xoh}")
        if any(v is not None for v in unc):
            unc_arr = np.array([v if v is not None else 0.0 for v in unc])
            ax.errorbar(u_exp, z, xerr=unc_arr, fmt="none", ecolor="gray", alpha=0.35, lw=1)
    ax.axvline(U_REF, color="#64748b", ls=":", lw=1.1, label=f"U_ref = {U_REF} m/s")
    ax.set_xlabel("U_x (m/s)")
    ax.set_ylabel("z (m)")
    ax.set_title("Wake velocity profiles vs height")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)

    ax = axes[1]
    xohs = []
    rmses = []
    for xoh, prof in report.get("wake_profiles", {}).items():
        m = prof.get("metrics", {})
        if np.isfinite(m.get("rmse", np.nan)):
            xohs.append(float(xoh))
            rmses.append(m["rmse"])
    if xohs:
        ax.bar([str(v) for v in xohs], rmses, color="#475569", alpha=0.85)
        ax.axhline(0.8, color="red", ls="--", lw=1, label="10% of U_ref = 0.8 m/s NRMSE gate")
        ax.set_xlabel("x/H")
        ax.set_ylabel("Wake RMSE (m/s)")
        ax.set_title("Wake RMSE by station")
        ax.grid(alpha=0.3, axis="y")
        ax.legend(fontsize=7)

    ax = axes[2]
    taps = report.get("surface_pressure", {}).get("taps", [])
    labels = [t["tap"] for t in taps]
    cp_exp = [t["Cp_experiment"] for t in taps]
    cp_cfd = [t["Cp_cfd"] if t["Cp_cfd"] is not None else float("nan") for t in taps]
    xpos = np.arange(len(labels))
    width = 0.35
    ax.bar(xpos - width / 2, cp_exp, width, color="#0ea5e9", alpha=0.85, label="AIJ placeholder Cp")
    ax.bar(xpos + width / 2, cp_cfd, width, color="#f59e0b", alpha=0.85, label="CFD Cp (n/a → 0)")
    ax.set_xticks(xpos)
    ax.set_xticklabels(labels, rotation=15, fontsize=8)
    ax.set_ylabel("Pressure coefficient Cp")
    ax.set_title("Surface pressure coefficient (CFD surface taps missing)")
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=7)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"Wrote {out_png}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    cfd_wake = load_cfd_wake(CFD_DIR)
    cfd_vert = load_cfd_leeward_vertical(CFD_DIR)
    aij = load_aij_placeholder(PLACEHOLDER_PATH)

    surface = compare_surface_pressure(CFD_DIR, aij)
    wake = compare_wake_profiles(cfd_wake, aij)
    leeward = compare_leeward_vertical(cfd_vert, aij)

    report = {
        "project": "PHI-FLOW",
        "lab": "Physics Hybrid Integrity Lab (PHI Lab), Nigeria",
        "evidence_label": "CFD_RANS_UNCONVERGED; AIJ experiment = placeholder (synthetic stand-in)",
        "cfd_solver": "OpenFOAM v2406 simpleFoam, kOmegaSST RAS",
        "cfd_cells": 50056,
        "building": {"H_m": H_BUILDING, "W_m": 10.0, "D_m": 10.0},
        "reference": {"U_ref_mps": U_REF, "z_ref_m": Z_REF, "z0_m": Z0},
        "aij_source": aij.get("source", ""),
        "aij_status": aij.get("status", ""),
        "surface_pressure": surface,
        "wake_profiles": wake,
        "leeward_vertical": leeward,
    }

    metrics_path = OUT_DIR / "compare_openfoam_aij_metrics.json"
    md_path = OUT_DIR / "compare_openfoam_aij_report.md"
    png_path = OUT_DIR / "openfoam_vs_aij_case_a.png"

    write_json_report(metrics_path, report)
    write_markdown_report(md_path, report)
    plot_wake_comparison(report, png_path)

    print(f"Wrote {metrics_path}")
    print(f"Wrote {md_path}")
    print(f"Wrote {png_path}")
    print(f"CFD surface taps missing: {surface['n_missing']}")
    print(f"AIJ placeholder written to: {PLACEHOLDER_PATH}")


if __name__ == "__main__":
    main()
