"""Phase 4.15: Analyze 3-mesh GCI / grid sensitivity across coarse, medium, and fine OpenFOAM runs."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _read_csv(path: Path) -> dict[str, np.ndarray]:
    with path.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return {k: np.array([float(r[k]) for r in rows], dtype=np.float64) for k in rows[0]}


def _cell_count(checkmesh_log: Path) -> int:
    for line in checkmesh_log.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "cells:" in line:
            parts = line.strip().split()
            for p in parts:
                if p.isdigit():
                    return int(p)
    return 0


def _wake_stats(wake: dict[str, np.ndarray]) -> tuple[float, float, float]:
    mask = wake["x"] > 5.0
    xs, us = wake["x"][mask], wake["U_0"][mask]
    idx = int(np.argmin(us))
    min_u = float(us[idx])
    min_x = float(xs[idx])
    # First zero-crossing after min_u gives reattachment coordinate (relative to leeward wall x=5 m)
    reatt_x = float("nan")
    for k in range(idx, len(us) - 1):
        if us[k] <= 0.0 and us[k + 1] > 0.0:
            t = -us[k] / (us[k + 1] - us[k])
            reatt_x = float(xs[k] + t * (xs[k + 1] - xs[k]))
            break
    wake_len = reatt_x - 5.0 if np.isfinite(reatt_x) else float("nan")
    return min_u, min_x, wake_len


def main() -> None:
    root = Path("results/openfoam_multidir")
    tags = ("gci_coarse", "gci_medium", "gci_fine")
    data = {}
    for tag in tags:
        csv_p = root / tag / "dir_0" / "wake_centerline_z10_k_p_U.csv"
        cm_p = root / tag / "log.checkMesh"
        if not csv_p.exists():
            print(f"Missing {csv_p}")
            return
        wake = _read_csv(csv_p)
        n_cells = _cell_count(cm_p) if cm_p.exists() else 0
        min_u, min_x, wake_len = _wake_stats(wake)
        data[tag] = {
            "cells": n_cells,
            "min_u_x_mps": round(min_u, 4),
            "min_u_x_loc_m": round(min_x, 2),
            "wake_length_m": round(wake_len, 3) if np.isfinite(wake_len) else None,
            "wake_L_over_H": round(wake_len / 20.0, 3) if np.isfinite(wake_len) else None,
            "wake": wake,
        }

    # Centerline RMS difference (outside building x in [-5, 5])
    in_b = (data["gci_fine"]["wake"]["x"] >= -5.0) & (data["gci_fine"]["wake"]["x"] <= 5.0)
    u_c = data["gci_coarse"]["wake"]["U_0"][~in_b]
    u_m = data["gci_medium"]["wake"]["U_0"][~in_b]
    u_f = data["gci_fine"]["wake"]["U_0"][~in_b]
    rms_cm = float(np.sqrt(np.mean((u_c - u_m) ** 2)))
    rms_mf = float(np.sqrt(np.mean((u_m - u_f) ** 2)))

    # Exact Celik et al. (2008) JFE 130(7):078001 fixed-point GCI (NO assumed p=2!)
    L1 = data["gci_fine"]["wake_length_m"]
    L2 = data["gci_medium"]["wake_length_m"]
    L3 = data["gci_coarse"]["wake_length_m"]
    N1, N2, N3 = data["gci_fine"]["cells"], data["gci_medium"]["cells"], data["gci_coarse"]["cells"]
    gci_info = {}
    if all(v is not None and v > 0 for v in (L1, L2, L3)) and min(N1, N2, N3) > 0:
        import math
        r21 = (N1 / N2) ** (1.0 / 3.0)
        r32 = (N2 / N3) ** (1.0 / 3.0)
        eps21 = L2 - L1
        eps32 = L3 - L2
        s = 1.0 if (eps32 / eps21) > 0 else -1.0
        ratio = abs(eps32 / eps21)
        p_obs = 1.0
        for _ in range(200):
            if (r21**p_obs - s) > 0 and (r32**p_obs - s) > 0:
                q = math.log((r21**p_obs - s) / (r32**p_obs - s))
            else:
                q = 0.0
            rhs = abs(math.log(ratio) + q) / math.log(r21)
            p_new = 0.5 * p_obs + 0.5 * max(0.05, min(rhs, 10.0))
            if abs(p_new - p_obs) < 1e-7:
                p_obs = p_new
                break
            p_obs = p_new
        e21 = abs((L1 - L2) / L1)
        e32 = abs((L2 - L3) / L2)
        gci_fine_pct = 100.0 * 1.25 * e21 / max(r21**p_obs - 1.0, 1e-9)
        gci_med_pct = 100.0 * 1.25 * e32 / max(r32**p_obs - 1.0, 1e-9)
        asymp = (r21**p_obs) * (gci_fine_pct / max(gci_med_pct, 1e-12))
        gci_info = {
            "r21": round(float(r21), 4),
            "r32": round(float(r32), 4),
            "e21_rel_pct": round(float(100 * e21), 3),
            "e32_rel_pct": round(float(100 * e32), 3),
            "convergence_type": "monotonic" if s > 0 else "oscillatory",
            "p_observed_celik": round(float(p_obs), 4),
            "gci_medium_pct": round(float(gci_med_pct), 3),
            "gci_fine_pct": round(float(gci_fine_pct), 3),
            "asymptotic_range_ratio": round(float(asymp), 4),
            "note": "Exact Celik et al. (2008) fixed-point equation; grid independence NOT claimed.",
        }

    summary = {
        "data_source": "CFD_RANS",
        "meshes": {k: {mk: mv for mk, mv in v.items() if mk != "wake"} for k, v in data.items()},
        "centerline_rms_coarse_vs_medium_mps": round(rms_cm, 4),
        "centerline_rms_medium_vs_fine_mps": round(rms_mf, 4),
        "gci_wake_length": gci_info,
    }
    out_dir = root / "gci_summary"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "gci_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(9.0, 4.7), constrained_layout=True)
    for tag, lbl, ls in (("gci_coarse", "Coarse", ":"), ("gci_medium", "Medium", "--"), ("gci_fine", "Fine", "-")):
        w = data[tag]["wake"]
        u_plot = np.where((w["x"] >= -5.0) & (w["x"] <= 5.0), np.nan, w["U_0"])
        ax.plot(w["x"], u_plot, ls=ls, lw=2.0, label=f"{lbl} ({data[tag]['cells']:,} cells, L_w={data[tag]['wake_length_m']} m)")
    ax.axvspan(-5, 5, color="#cbd5e1", alpha=0.65, label="Building")
    ax.axhline(0, color="k", lw=0.8, alpha=0.5)
    ax.set_title("PHI-FLOW v0.3.0 [CFD_RANS] — 3-Mesh Grid Sensitivity (dir=0°, y=0, z=10 m)")
    ax.set_xlabel("x ENU (m)")
    ax.set_ylabel("U_x (m/s)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.savefig(out_dir / "gci_centerline.png", dpi=150)
    plt.close(fig)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
