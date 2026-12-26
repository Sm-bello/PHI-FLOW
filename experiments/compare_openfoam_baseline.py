"""Compare converged OpenFOAM v2406 sampleDict CSVs against the analytical baseline."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import RegularGridInterpolator

from phi_flow.geometry import make_isolated_building
from phi_flow.reference import generate_analytical_urban_flow


def _read_csv(path: Path) -> dict[str, np.ndarray]:
    with path.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return {k: np.array([float(r[k]) for r in rows], dtype=np.float64) for k in rows[0]}


def main() -> None:
    of_dir = Path("results/openfoam_isolated_building")
    time_dirs = sorted([p for p in of_dir.iterdir() if p.is_dir() and p.name.isdigit()], key=lambda p: int(p.name))
    latest = time_dirs[-1]
    wake = _read_csv(latest / "wake_centerline_z10_k_p_U.csv")
    vert = _read_csv(latest / "leeward_vertical_x20_k_p_U.csv")

    geom = make_isolated_building(20.0, 10.0)
    ana = generate_analytical_urban_flow(
        geom, nx=66, ny=30, nz=24, u_ref=8.0, z_ref=20.0, z0=0.5, wind_dir_deg=0.0, gust_amplitude=0.0
    )
    iu = RegularGridInterpolator((ana.x, ana.y, ana.z), ana.u, bounds_error=False, fill_value=np.nan)

    pts_wake = np.column_stack([wake["x"], np.zeros_like(wake["x"]), np.full_like(wake["x"], 10.0)])
    pts_vert = np.column_stack([np.full_like(vert["z"], 20.0), np.zeros_like(vert["z"]), vert["z"]])
    ana_u_wake = iu(pts_wake)
    ana_u_vert = iu(pts_vert)

    in_bldg = (wake["x"] >= -5.0) & (wake["x"] <= 5.0)
    of_u_wake = np.where(in_bldg, np.nan, wake["U_0"])
    ana_u_wake = np.where(in_bldg, np.nan, ana_u_wake)

    ok_w = np.isfinite(of_u_wake) & np.isfinite(ana_u_wake)
    ok_v = np.isfinite(vert["U_0"]) & np.isfinite(ana_u_vert)
    rmse_w = float(np.sqrt(np.mean((of_u_wake[ok_w] - ana_u_wake[ok_w]) ** 2)))
    rmse_v = float(np.sqrt(np.mean((vert["U_0"][ok_v] - ana_u_vert[ok_v]) ** 2)))

    min_idx_v = int(np.argmin(vert["U_0"]))
    print(f"Latest OpenFOAM time dir: {latest.name}")
    print(f"Wake centerline RMSE (Analytical vs OpenFOAM v2406): {rmse_w:.3f} m/s")
    print(f"Leeward vertical RMSE (x=20 m): {rmse_v:.3f} m/s")
    print(f"OpenFOAM min wake centerline U_x: {np.nanmin(of_u_wake):.3f} m/s")
    print(f"OpenFOAM min leeward vertical U_x: {vert['U_0'][min_idx_v]:.3f} m/s at z={vert['z'][min_idx_v]:.1f} m")

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), constrained_layout=True)
    fig.suptitle(
        f"PHI-FLOW: OpenFOAM v2406 simpleFoam (50,056 cells, iter {latest.name}) vs Analytical Baseline",
        fontweight="bold",
    )

    axes[0].plot(wake["x"], of_u_wake, "o-", ms=3.5, lw=1.8, label="OpenFOAM v2406 kOmegaSST")
    axes[0].plot(wake["x"], ana_u_wake, "--", lw=1.6, label="Analytical Baseline")
    axes[0].axvspan(-5, 5, color="#cbd5e1", alpha=0.7, label="Building (x in [-5, 5])")
    axes[0].axhline(0, color="k", lw=0.8, alpha=0.4)
    axes[0].set_title(f"Wake Centerline U_x (y=0, z=10 m) — RMSE={rmse_w:.2f} m/s")
    axes[0].set_xlabel("x ENU (m)")
    axes[0].set_ylabel("U_x (m/s)")
    axes[0].grid(alpha=0.3)
    axes[0].legend(fontsize=8)

    axes[1].plot(vert["U_0"], vert["z"], "o-", ms=3.5, lw=1.8, label="OpenFOAM v2406 kOmegaSST")
    axes[1].plot(ana_u_vert, vert["z"], "--", lw=1.6, label="Analytical Baseline")
    axes[1].axhline(20, color="#64748b", ls=":", lw=1.1, label="Roof height H=20 m")
    axes[1].axvline(0, color="k", lw=0.8, alpha=0.4)
    axes[1].set_title(f"Leeward Vertical Profile (x=20 m, y=0) — RMSE={rmse_v:.2f} m/s")
    axes[1].set_xlabel("U_x (m/s)")
    axes[1].set_ylabel("z ENU (m)")
    axes[1].grid(alpha=0.3)
    axes[1].legend(fontsize=8)

    out_png = of_dir / "openfoam_vs_baseline.png"
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"Wrote {out_png}")


if __name__ == "__main__":
    main()
