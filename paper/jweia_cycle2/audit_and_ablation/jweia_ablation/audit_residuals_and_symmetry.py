"""Audit final residuals, export timestamps, and exact 4-orbit rotational/mirror symmetry."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import numpy as np

REPO = Path(r"C:\Users\User\Desktop\COMPLETED_PROJECTS\PHI-FLOW")
GCI_WL1_DIR = Path(r"C:\Users\User\.gemini\antigravity\brain\f50cea42-de82-41d4-b4d2-890bcd7b6ed6\jweia_ablation\gci_uniform")


def parse_log(log_path: Path) -> dict:
    txt = log_path.read_text(encoding="utf-8", errors="ignore")
    times = re.findall(r"^Time = (\d+)", txt, re.M)
    t_last = int(times[-1]) if times else -1
    block = txt[txt.rfind(f"Time = {t_last}"):] if times else txt[-1500:]
    def g(pat: str) -> str:
        m = re.search(pat, block)
        return m.group(1) if m else "-"
    p_inits = re.findall(r"Solving for p, Initial residual = ([0-9eE+\-\.]+)", block)
    num_p = float(p_inits[0]) if p_inits else float("nan")
    num_ux = float(g(r"Solving for Ux, Initial residual = ([0-9eE+\-\.]+)")) if g(r"Solving for Ux, Initial residual = ([0-9eE+\-\.]+)") != "-" else float("nan")
    num_uy = float(g(r"Solving for Uy, Initial residual = ([0-9eE+\-\.]+)")) if g(r"Solving for Uy, Initial residual = ([0-9eE+\-\.]+)") != "-" else float("nan")
    num_uz = float(g(r"Solving for Uz, Initial residual = ([0-9eE+\-\.]+)")) if g(r"Solving for Uz, Initial residual = ([0-9eE+\-\.]+)") != "-" else float("nan")
    num_k = float(g(r"Solving for k, Initial residual = ([0-9eE+\-\.]+)")) if g(r"Solving for k, Initial residual = ([0-9eE+\-\.]+)") != "-" else float("nan")
    e_str = g(r"Solving for epsilon, Initial residual = ([0-9eE+\-\.]+)")
    o_str = g(r"Solving for omega, Initial residual = ([0-9eE+\-\.]+)")
    num_turb2 = float(e_str if e_str != "-" else o_str) if (e_str != "-" or o_str != "-") else float("nan")
    cont_g = g(r"global = ([0-9eE+\-\.]+)")
    # Strict residual criterion: all initial residuals <= 1e-4 AND no bounding in tail 200 lines
    tail = "\n".join(txt.splitlines()[-200:])
    n_bound = len(re.findall(r"\bbounding\s+(?:k|epsilon|omega)\b", tail))
    vals = [v for v in (num_p, num_ux, num_uy, num_uz, num_k, num_turb2) if np.isfinite(v)]
    converged = bool(len(vals) >= 5 and max(vals) <= 1e-4 and n_bound == 0)
    return {
        "final_time": t_last,
        "Ux_init": num_ux,
        "Uy_init": num_uy,
        "Uz_init": num_uz,
        "p_init": num_p,
        "k_init": num_k,
        "eps_or_omega_init": num_turb2,
        "cont_global": cont_g,
        "trailing_bounding": n_bound,
        "status_label": "CFD_RANS_CONVERGED" if converged else "CFD_RANS_UNCONVERGED",
    }


def load_enu_csv(p: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    with p.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    xs = sorted({float(r["x"]) for r in rows})
    ys = sorted({float(r["y"]) for r in rows})
    zs = sorted({float(r["z"]) for r in rows})
    xm = {v: i for i, v in enumerate(xs)}
    ym = {v: i for i, v in enumerate(ys)}
    zm = {v: i for i, v in enumerate(zs)}
    U = np.zeros((len(xs), len(ys), len(zs), 3), dtype=np.float64)
    for r in rows:
        U[xm[float(r["x"])], ym[float(r["y"])], zm[float(r["z"])]] = [float(r["U_0"]), float(r["U_1"]), float(r["U_2"])]
    return np.array(xs), np.array(ys), np.array(zs), U


def main() -> None:
    root = REPO / "results" / "openfoam_multidir"
    cases = [
        ("quadrant/dir_0", root / "quadrant" / "dir_0" / "log.simpleFoam.stage2"),
        ("quadrant/dir_15", root / "quadrant" / "dir_15" / "log.simpleFoam.stage2"),
        ("quadrant/dir_30", root / "quadrant" / "dir_30" / "log.simpleFoam.stage2"),
        ("quadrant/dir_45", root / "quadrant" / "dir_45" / "log.simpleFoam.stage2"),
        ("quadrant/dir_60", root / "quadrant" / "dir_60" / "log.simpleFoam.stage2"),
        ("quadrant/dir_75", root / "quadrant" / "dir_75" / "log.simpleFoam.stage2"),
        ("quadrant/dir_90", root / "quadrant" / "dir_90" / "log.simpleFoam.stage2"),
        ("gci_coarse (wl=0, orig)", root / "gci_coarse" / "dir_0" / "log.simpleFoam.stage2"),
        ("gci_coarse_wl1 (new)", GCI_WL1_DIR / "log.simpleFoam.stage2"),
        ("gci_medium (wl=1)", root / "gci_medium" / "dir_0" / "log.simpleFoam.stage2"),
        ("gci_fine (wl=1)", root / "gci_fine" / "dir_0" / "log.simpleFoam.stage2"),
        ("isolated_v02 (kOmegaSST)", REPO / "results" / "openfoam_isolated_building" / "log.simpleFoam"),
    ]
    res_rows = []
    print("=== FINAL RESIDUAL AUDIT ===")
    for name, lp in cases:
        if not lp.exists():
            continue
        info = parse_log(lp)
        info["case"] = name
        res_rows.append(info)
        print(
            f"{name:26s} | T={info['final_time']:3d} | Ux={info['Ux_init']:.2e} Uy={info['Uy_init']:.2e} Uz={info['Uz_init']:.2e} "
            f"| p={info['p_init']:.2e} k={info['k_init']:.2e} e/w={info['eps_or_omega_init']:.2e} "
            f"| cont={info['cont_global']:>10s} | bnd={info['trailing_bounding']:2d} | {info['status_label']}"
        )

    # Verify exact rotational/mirror symmetry: reflect across diagonal y = x maps
    # wind angle theta -> 90 - theta, swapping (x, y) -> (y, x) and (u, v) -> (v, u), w -> w!
    print("\n=== DIAGONAL MIRROR SYMMETRY CHECK (theta <-> 90-theta) ===")
    sym_rows = []
    for d1, d2 in ((0, 90), (15, 75), (30, 60)):
        _, _, _, U1 = load_enu_csv(root / "quadrant" / f"dir_{d1}" / "enu_grid_3d_k_p_U.csv")
        _, _, _, U2 = load_enu_csv(root / "quadrant" / f"dir_{d2}" / "enu_grid_3d_k_p_U.csv")
        U1_mir = np.transpose(U1, (1, 0, 2, 3))[:, :, :, [1, 0, 2]]
        diff = U2 - U1_mir
        rmse = float(np.sqrt(np.mean(np.sum(diff**2, axis=-1))))
        max_abs = float(np.max(np.abs(diff)))
        u_ref = float(np.percentile(np.linalg.norm(U1, axis=-1), 95))
        sym_rows.append({"pair": f"{d1}<->{d2}", "rmse_mps": round(rmse, 5), "nrmse_pct": round(100 * rmse / u_ref, 4), "max_abs_mps": round(max_abs, 5)})
        print(f"{d1:2d}° <-> {d2:2d}°: vector RMSE = {rmse:.5f} m/s ({100*rmse/u_ref:.4f}% of U_ref), max |Δ| = {max_abs:.5f} m/s")

    out = {"residual_audit": res_rows, "symmetry_check": sym_rows}
    out_p = GCI_WL1_DIR.parent / "cfd_residual_and_symmetry_audit.json"
    out_p.write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
