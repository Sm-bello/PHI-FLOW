"""Exact Celik et al. (2008) / Roache non-uniform-ratio GCI analysis for uniform wake_level=1 meshes.

Compares:
  - gci_coarse_wl1 (NEW, isolated artifact dir, 26,676 cells, wake_level=1)
  - gci_medium     (v0.4.0 repo, read-only, 52,744 cells, wake_level=1)
  - gci_fine       (v0.4.0 repo, read-only, 96,672 cells, wake_level=1)

Also compares side-by-side against original v0.4.0 (where coarse had wake_level=0).
Does NOT modify or replace any file inside PHI-FLOW.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_GCI = Path(r"C:\Users\User\Desktop\COMPLETED_PROJECTS\PHI-FLOW\results\openfoam_multidir")
OUT_DIR = Path(__file__).resolve().parent / "gci_uniform"


def _read_csv(path: Path) -> dict[str, np.ndarray]:
    with path.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return {k: np.array([float(r[k]) for r in rows], dtype=np.float64) for k in rows[0]}


def _cell_count(checkmesh_log: Path) -> int:
    for line in checkmesh_log.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "cells:" in line:
            for p in line.strip().split():
                if p.isdigit():
                    return int(p)
    return 0


def _wake_stats(wake: dict[str, np.ndarray]) -> tuple[float, float, float]:
    mask = wake["x"] > 5.0
    xs, us = wake["x"][mask], wake["U_0"][mask]
    idx = int(np.argmin(us))
    min_u, min_x = float(us[idx]), float(xs[idx])
    reatt_x = float("nan")
    for k in range(idx, len(us) - 1):
        if us[k] <= 0.0 and us[k + 1] > 0.0:
            t = -us[k] / (us[k + 1] - us[k])
            reatt_x = float(xs[k] + t * (xs[k + 1] - xs[k]))
            break
    return min_u, min_x, (reatt_x - 5.0 if np.isfinite(reatt_x) else float("nan"))


def celik_gci(phi1: float, phi2: float, phi3: float, N1: int, N2: int, N3: int) -> dict:
    """Exact Celik et al. (2008) JFE 130(7):078001 fixed-point GCI calculation."""
    r21 = (N1 / N2) ** (1.0 / 3.0)
    r32 = (N2 / N3) ** (1.0 / 3.0)
    eps21 = phi2 - phi1
    eps32 = phi3 - phi2
    if abs(eps21) < 1e-12 or abs(eps32) < 1e-12:
        return {"status": "degenerate_zero_diff", "r21": r21, "r32": r32}
    s = 1.0 if (eps32 / eps21) > 0 else -1.0
    ratio = abs(eps32 / eps21)
    # Fixed-point iteration for p: (1/ln(r21)) * |ln(ratio) + q(p)|
    p = 1.0
    converged = False
    for _ in range(200):
        q = math.log((r21**p - s) / max(r32**p - s, 1e-12)) if (r21**p - s) > 0 and (r32**p - s) > 0 else 0.0
        rhs = abs(math.log(ratio) + q) / math.log(r21)
        p_new = 0.5 * p + 0.5 * max(0.05, min(rhs, 10.0))
        if abs(p_new - p) < 1e-7:
            p = p_new
            converged = True
            break
        p = p_new
    e_a21 = abs((phi1 - phi2) / phi1)
    e_a32 = abs((phi2 - phi3) / phi2)
    gci_fine = 1.25 * e_a21 / max(r21**p - 1.0, 1e-9)
    gci_med = 1.25 * e_a32 / max(r32**p - 1.0, 1e-9)
    asymp_ratio = (r21**p) * (gci_fine / max(gci_med, 1e-12))
    return {
        "r21": round(r21, 4),
        "r32": round(r32, 4),
        "eps21": round(eps21, 4),
        "eps32": round(eps32, 4),
        "convergence_type": "monotonic" if s > 0 else "oscillatory",
        "p_observed_exact": round(p, 4),
        "p_fixed_point_converged": converged,
        "e_a21_pct": round(100.0 * e_a21, 3),
        "e_a32_pct": round(100.0 * e_a32, 3),
        "gci_fine_pct": round(100.0 * gci_fine, 3),
        "gci_medium_pct": round(100.0 * gci_med, 3),
        "asymptotic_range_ratio": round(asymp_ratio, 4),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    meshes = {
        "coarse_wl0_orig": (REPO_GCI / "gci_coarse" / "dir_0" / "wake_centerline_z10_k_p_U.csv", REPO_GCI / "gci_coarse" / "log.checkMesh"),
        "coarse_wl1_new": (OUT_DIR / "wake_centerline_z10_k_p_U.csv", OUT_DIR / "log.checkMesh"),
        "medium_wl1": (REPO_GCI / "gci_medium" / "dir_0" / "wake_centerline_z10_k_p_U.csv", REPO_GCI / "gci_medium" / "log.checkMesh"),
        "fine_wl1": (REPO_GCI / "gci_fine" / "dir_0" / "wake_centerline_z10_k_p_U.csv", REPO_GCI / "gci_fine" / "log.checkMesh"),
    }
    stats = {}
    wakes = {}
    for k, (cp, mp) in meshes.items():
        w = _read_csv(cp)
        wakes[k] = w
        n = _cell_count(mp)
        mu, mx, lw = _wake_stats(w)
        stats[k] = {"cells": n, "min_u_x_mps": round(mu, 4), "min_u_x_loc_m": round(mx, 2), "wake_length_m": round(lw, 4), "wake_L_over_H": round(lw / 20.0, 4)}

    in_b = (wakes["fine_wl1"]["x"] >= -5.0) & (wakes["fine_wl1"]["x"] <= 5.0)
    rms_c1_m = float(np.sqrt(np.mean((wakes["coarse_wl1_new"]["U_0"][~in_b] - wakes["medium_wl1"]["U_0"][~in_b]) ** 2)))
    rms_m_f = float(np.sqrt(np.mean((wakes["medium_wl1"]["U_0"][~in_b] - wakes["fine_wl1"]["U_0"][~in_b]) ** 2)))
    rms_c0_m = float(np.sqrt(np.mean((wakes["coarse_wl0_orig"]["U_0"][~in_b] - wakes["medium_wl1"]["U_0"][~in_b]) ** 2)))

    out = {
        "data_source": "CFD_RANS",
        "meshes": stats,
        "centerline_rms_mps": {
            "coarse_wl0_to_medium": round(rms_c0_m, 4),
            "coarse_wl1_to_medium": round(rms_c1_m, 4),
            "medium_to_fine": round(rms_m_f, 4),
        },
        "celik_gci_wake_length_uniform_wl1": celik_gci(
            stats["fine_wl1"]["wake_length_m"],
            stats["medium_wl1"]["wake_length_m"],
            stats["coarse_wl1_new"]["wake_length_m"],
            stats["fine_wl1"]["cells"],
            stats["medium_wl1"]["cells"],
            stats["coarse_wl1_new"]["cells"],
        ),
        "celik_gci_min_ux_uniform_wl1": celik_gci(
            stats["fine_wl1"]["min_u_x_mps"],
            stats["medium_wl1"]["min_u_x_mps"],
            stats["coarse_wl1_new"]["min_u_x_mps"],
            stats["fine_wl1"]["cells"],
            stats["medium_wl1"]["cells"],
            stats["coarse_wl1_new"]["cells"],
        ),
    }
    (OUT_DIR / "gci_uniform_metrics.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    # Quick comparison plot
    fig, ax = plt.subplots(figsize=(9.2, 4.6), constrained_layout=True)
    for k, lbl, ls, col in (
        ("coarse_wl0_orig", f"Coarse orig wl=0 ({stats['coarse_wl0_orig']['cells']:,})", ":", "#94a3b8"),
        ("coarse_wl1_new", f"Coarse new wl=1 ({stats['coarse_wl1_new']['cells']:,})", "-.", "#f59e0b"),
        ("medium_wl1", f"Medium wl=1 ({stats['medium_wl1']['cells']:,})", "--", "#0284c7"),
        ("fine_wl1", f"Fine wl=1 ({stats['fine_wl1']['cells']:,})", "-", "#0f172a"),
    ):
        w = wakes[k]
        up = np.where((w["x"] >= -5.0) & (w["x"] <= 5.0), np.nan, w["U_0"])
        ax.plot(w["x"], up, ls=ls, lw=1.9, color=col, label=f"{lbl}, L_w={stats[k]['wake_length_m']:.2f} m")
    ax.axvspan(-5, 5, color="#cbd5e1", alpha=0.65, label="Building")
    ax.axhline(0, color="k", lw=0.8, alpha=0.5)
    ax.set_title("PHI-FLOW [CFD_RANS] — Original vs. Uniform wake_level=1 Grid Refinement (dir=0°, y=0, z=10 m)")
    ax.set_xlabel("x ENU (m)"); ax.set_ylabel("U_x (m/s)"); ax.legend(fontsize=8); ax.grid(alpha=0.3)
    fig.savefig(OUT_DIR / "fig_gci_uniform.png", dpi=180)
    plt.close(fig)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
