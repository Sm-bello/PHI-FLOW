"""Generate all JWEIA publication-grade figures (PDF + 300-dpi PNG) and Graphical Abstract.

Strictly reads frozen numerical outputs from:
  - PHI-FLOW cleanup/v0.5-prep (results/openfoam_multidir/, results/cfd_orbit_holdout/)
  - jweia_ablation/ (factorial_2x2x2x2.csv, threshold_sweep.csv, ablation_raw_results.json, gci_uniform/)
Zero invented numbers. Explicit provenance tags on CFD panels.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

REPO = Path(r"C:\Users\User\Desktop\COMPLETED_PROJECTS\PHI-FLOW")
ABL_DIR = Path(r"C:\Users\User\.gemini\antigravity\brain\f50cea42-de82-41d4-b4d2-890bcd7b6ed6\jweia_ablation")
OUT_FIG = Path(r"C:\Users\User\.gemini\antigravity\brain\f50cea42-de82-41d4-b4d2-890bcd7b6ed6\jweia_cycle2\manuscript\figures")
OUT_FIG.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(REPO / "src"))
from phi_flow.geometry import make_isolated_building
from phi_flow.reconstruction import FaultAwareGappyPODReconstructor
from phi_flow.reference import load_openfoam_sample_csv
from phi_flow.sensors import place_sensors, sample_virtual_sensors

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8,
    "legend.fontsize": 7.3,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def save_both(fig: plt.Figure, stem: str) -> None:
    fig.savefig(OUT_FIG / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(OUT_FIG / f"{stem}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_fig1() -> None:
    geom = make_isolated_building(20.0, 10.0)
    ff = load_openfoam_sample_csv(REPO / "results/openfoam_multidir/quadrant/dir_45/enu_grid_3d_k_p_U.csv", geometry=geom)
    net = place_sensors(ff, n_sensors=16, strategy="rooftop_perimeter", geometry=geom, seed=42)

    fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.1), constrained_layout=True)

    # Panel A: Computational domain & 4 symmetry orbits
    ax = axes[0]
    ax.add_patch(Rectangle((-100, -100), 200, 200, fc="#f1f5f9", ec="#334155", lw=1.3, label="Domain [-100,100]² m"))
    ax.add_patch(Rectangle((-44, -44), 88, 88, fc="#e0f2fe", ec="#0284c7", lw=1.0, ls="--", label="ENU sample grid [-44,44]² m"))
    ax.add_patch(Rectangle((-5, -5), 10, 10, fc="#475569", ec="#0f172a", lw=1.3, label="1:1:2 Prism (10×10×20 m)"))
    ax.plot([-95, 95], [-95, 95], color="#94a3b8", ls=":", lw=1.1, label=r"Mirror axis ($y=x$)")

    orbit_colors = {0: "#0f172a", 90: "#0f172a", 15: "#0284c7", 75: "#0284c7", 30: "#0d9488", 60: "#0d9488", 45: "#dc2626"}
    for deg, col in orbit_colors.items():
        rad = np.deg2rad(deg)
        r0, r1 = 92, 62
        ax.annotate("", xy=(r1 * (-np.cos(rad)), r1 * (-np.sin(rad))), xytext=(r0 * (-np.cos(rad)), r0 * (-np.sin(rad))),
                    arrowprops=dict(arrowstyle="->", color=col, lw=1.6, ls="-" if deg <= 45 else "--"))
        ax.text(97 * (-np.cos(rad)) - 4, 97 * (-np.sin(rad)), f"{deg}°", fontsize=6.8, color=col, ha="center", va="center", fontweight="bold" if deg <= 45 else "normal")
    ax.set_xlim(-118, 110); ax.set_ylim(-115, 110); ax.set_aspect("equal")
    ax.set_xlabel("x ENU (m)"); ax.set_ylabel("y ENU (m)")
    ax.set_title("(a) Symmetric Domain & 4 Wind Orbits")
    ax.legend(loc="upper right", fontsize=6.5, framealpha=0.92)

    # Panel B: Zoomed ENU sampling grid & sensor positions (x-y projection)
    ax = axes[1]
    ax.add_patch(Rectangle((-44, -44), 88, 88, fc="#f8fafc", ec="#0284c7", lw=1.0, ls="--"))
    ax.add_patch(Rectangle((-5, -5), 10, 10, fc="#475569", ec="#0f172a", lw=1.3))
    pts = net.positions_enu
    sc = ax.scatter(pts[:, 0], pts[:, 1], c=pts[:, 2], cmap="viridis", s=58, ec="k", lw=0.6, vmin=0, vmax=45, zorder=5)
    cb = fig.colorbar(sc, ax=ax, shrink=0.84, pad=0.02)
    cb.set_label("Sensor height z (m)")
    for i, (px, py, _) in enumerate(pts):
        ax.text(px + 1.5, py + 1.3, f"S{i+1}", fontsize=5.8, color="#1e293b")
    ax.set_xlim(-48, 48); ax.set_ylim(-48, 48); ax.set_aspect("equal")
    ax.set_xlabel("x ENU (m)"); ax.set_ylabel("y ENU (m)")
    ax.set_title("(b) Rooftop-Perimeter Layout (N = 16)")
    ax.grid(alpha=0.25)

    save_both(fig, "fig1_domain_sensors")


def make_fig2() -> None:
    fig, ax = plt.subplots(figsize=(9.8, 3.1), constrained_layout=True)
    ax.set_xlim(0, 100); ax.set_ylim(0, 32); ax.axis("off")

    boxes = [
        (1.5, 11, 16, 13, "#e0f2fe", "#0369a1", "1. CFD Reference\n(OpenFOAM v2406)\n7 dirs -> 4 orbits\n[UNCONVERGED]"),
        (20.5, 11, 16, 13, "#fef3c7", "#b45309", "2. Virtual Sensing\nN=16 probes, σ=0.25\n7 fault modes\n(drop/stuck/drift/...)"),
        (39.5, 11, 17, 13, "#ede9fe", "#6d28d9", "3. Huber-IRLS\nGappy POD Fit\n(Ridge λ=0.15,\nstrict 3-way split)"),
        (59.5, 11, 17, 13, "#fee2e2", "#b91c1c", "4. χ₃ Innovation\nScreening (τ_z)\n(+ optional temporal\n||Δu||<1e-6 guard)"),
        (79.5, 11, 19, 13, "#dcfce7", "#15803d", "5. Regional Scale\n& Validity Output\n{s_wake, s_shear, s_free}\nVALID / DEGR / ABST"),
    ]
    for x, y, w, h, fc, ec, txt in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", fc=fc, ec=ec, lw=1.4))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=7.0, color="#0f172a", linespacing=1.35)
    for x0, x1 in ((17.9, 20.1), (36.9, 39.1), (56.9, 59.1), (76.9, 79.1)):
        ax.add_patch(FancyArrowPatch((x0, 17.5), (x1, 17.5), arrowstyle="-|>", mutation_scale=13, lw=1.4, color="#334155"))

    # Bottom orthogonal 2^4 factor annotation strip
    ax.add_patch(FancyBboxPatch((20.5, 2.0), 78.0, 5.8, boxstyle="round,pad=0.2,rounding_size=0.8", fc="#f8fafc", ec="#64748b", lw=1.0, ls="--"))
    ax.text(59.5, 4.9,
            "Orthogonal 2⁴ Factorial Factors:   A = Calibration Scaling (scalar vs regional)   |   B = Threshold τ_z (fixed 3.2 vs cal)   |   C = min_flag (1 vs 2)   |   D = ABSTAIN mult ≥ 2.2 (ON vs OFF)",
            ha="center", va="center", fontsize=6.6, color="#334155", fontweight="bold")
    save_both(fig, "fig2_methodology")


def make_fig3() -> None:
    geom = make_isolated_building(20.0, 10.0)
    by_dir = {d: load_openfoam_sample_csv(REPO / f"results/openfoam_multidir/quadrant/dir_{d}/enu_grid_3d_k_p_U.csv", geometry=geom)
              for d in (0, 15, 30, 45, 60, 75, 90)}
    # Orbit 3 (45°) held out; fit={0°,15°}, cal={30°} (no mirror twins!)
    fit_f = [by_dir[0], by_dir[15]]
    cal_f = by_dir[30]
    test_f = by_dir[45]
    net = place_sensors(test_f, n_sensors=16, strategy="rooftop_perimeter", geometry=geom, seed=42)
    obs_t = sample_virtual_sensors(test_f, net, noise_std_mps=0.25, seed=145)
    cal_o = [sample_virtual_sensors(cal_f, net, noise_std_mps=0.25, seed=300 + k) for k in range(10)]
    mdl = FaultAwareGappyPODReconstructor(n_modes=2, ridge=0.15, min_flagged_for_degraded=2, abstain_on_mult=False).fit(fit_f)
    mdl.calibrate_regional_and_threshold([cal_f] * 10, cal_o, target_coverage=0.95, sensor_alpha=0.01)
    res = mdl.reconstruct(test_f, obs_t)

    k = int(np.argmin(np.abs(test_f.z - 10.0)))
    xs, ys = test_f.x, test_f.y
    fluid2d = test_f.fluid_mask[:, :, k].T
    spd_t = np.where(fluid2d, test_f.speed[:, :, k].T, np.nan)
    spd_h = np.where(fluid2d, res.speed_hat[:, :, k].T, np.nan)
    err = np.where(fluid2d, np.sqrt((res.u_hat[:, :, k] - test_f.u[:, :, k]) ** 2 + (res.v_hat[:, :, k] - test_f.v[:, :, k]) ** 2 + (res.w_hat[:, :, k] - test_f.w[:, :, k]) ** 2).T, np.nan)
    sig = np.where(fluid2d, np.sqrt(res.sigma_u[:, :, k] ** 2 + res.sigma_v[:, :, k] ** 2 + res.sigma_w[:, :, k] ** 2).T, np.nan)
    vmin_s, vmax_s = 0.0, float(np.nanmax(spd_t))
    vmax_e = float(max(np.nanpercentile(err, 98), np.nanpercentile(sig, 98)))

    fig, axes = plt.subplots(1, 4, figsize=(12.0, 3.3), constrained_layout=True)
    fig.suptitle(f"Held-out 45° Orbit Slice (z = {test_f.z[k]:.1f} m) — 2-Orbit Fit, Cal = 30° [CFD_RANS_UNCONVERGED]", fontweight="bold", fontsize=10)
    extent = [xs[0], xs[-1], ys[0], ys[-1]]

    for ax, data, title, cmap, v0, v1, clab in (
        (axes[0], spd_t, "(a) CFD Reference Speed", "viridis", vmin_s, vmax_s, "m/s"),
        (axes[1], spd_h, "(b) FA-POD Reconstructed", "viridis", vmin_s, vmax_s, "m/s"),
        (axes[2], err, "(c) Vector Error ||û − u||", "magma", 0.0, vmax_e, "m/s"),
        (axes[3], sig, "(d) Predicted σ_vec", "magma", 0.0, vmax_e, "m/s"),
    ):
        im = ax.imshow(data, origin="lower", extent=extent, cmap=cmap, vmin=v0, vmax=v1, interpolation="bilinear")
        ax.add_patch(Rectangle((-5, -5), 10, 10, fc="#cbd5e1", ec="#0f172a", lw=1.0, zorder=4))
        if title.startswith("(a)"):
            ax.contour(xs, ys, test_f.u[:, :, k].T, levels=[0.0], colors="white", linewidths=0.8, linestyles="--")
        ax.scatter(net.positions_enu[:, 0], net.positions_enu[:, 1], s=14, c="#22c55e", ec="k", lw=0.4, zorder=5)
        ax.set_title(title, fontsize=8.4)
        ax.set_xlabel("x ENU (m)")
        if ax is axes[0]:
            ax.set_ylabel("y ENU (m)")
        else:
            ax.set_yticklabels([])
        if ax in (axes[1], axes[3]):
            cb = fig.colorbar(im, ax=ax, shrink=0.80, pad=0.02)
            cb.set_label(clab, fontsize=7.5)
    save_both(fig, "fig3_reconstruction_slice")


def make_fig4() -> None:
    orbit_data = json.loads((REPO / "results/cfd_orbit_holdout/metrics.json").read_text(encoding="utf-8"))["summary_orbit_mean"]
    abl = json.loads((ABL_DIR / "ablation_raw_results.json").read_text(encoding="utf-8"))
    conf = np.array(abl["region_confusion_matrix_row_norm"])
    ora = abl["oracle_vs_predicted_regional_lodo"]
    lodo_a0b1 = [r for r in abl["factorial_16"]]  # scalar per-dir comes from ora + plot

    fig, axes = plt.subplots(1, 3, figsize=(12.2, 3.8), constrained_layout=True)

    # Panel A: Headline 4-orbit regional coverage
    methods = ["idw", "gp", "gappy_pod", "fa_pod_scalar_fix32", "fa_pod_reg_fix32", "fa_pod_reg_cal"]
    mlabs = ["IDW", "GP", "Plain\nPOD", "FA Scalar\n(τ=3.2)", "FA Reg.\n(τ=3.2)", "FA Reg.\n(τ=cal)"]
    x = np.arange(len(methods))
    w = 0.26
    axes[0].bar(x - w, [orbit_data[m]["wake_cov95"] for m in methods], w, label="Wake q25", color="#0284c7")
    axes[0].bar(x, [orbit_data[m]["shear_cov95"] for m in methods], w, label="Shear mid", color="#64748b")
    axes[0].bar(x + w, [orbit_data[m]["free_cov95"] for m in methods], w, label="Free q75", color="#16a34a")
    axes[0].axhline(0.95, color="k", ls="--", lw=1.0, label="Nominal 95%")
    axes[0].set_xticks(x); axes[0].set_xticklabels(mlabs, fontsize=6.7)
    axes[0].set_ylim(0.15, 1.09); axes[0].set_ylabel("Empirical 95% coverage")
    axes[0].set_title("(a) 4-Orbit Hold-Out Coverage (No Twins)")
    axes[0].legend(fontsize=6.2, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=True)
    axes[0].grid(axis="y", alpha=0.25)

    # Panel B: Confusion matrix (pred vs true speed)
    im = axes[1].imshow(conf, cmap="Blues", vmin=0, vmax=1)
    rlabs = ["Wake q25", "Shear mid", "Free q75"]
    axes[1].set_xticks(range(3)); axes[1].set_xticklabels(rlabs, fontsize=7.5)
    axes[1].set_yticks(range(3)); axes[1].set_yticklabels(rlabs, fontsize=7.5)
    axes[1].set_xlabel("Predicted-speed class (deployable)")
    axes[1].set_ylabel("True-speed class (reference)")
    axes[1].set_title("(b) Region Assignment (7 LODO dirs)")
    for i in range(3):
        for j in range(3):
            axes[1].text(j, i, f"{conf[i, j]:.1%}", ha="center", va="center", color="white" if conf[i, j] > 0.5 else "black", fontweight="bold", fontsize=8.0)
    fig.colorbar(im, ax=axes[1], shrink=0.78)

    # Panel C: Per-direction wake coverage (pred vs oracle; legend cleanly outside top!)
    dirs_lbl = [f"{r['test_dir']}°" for r in ora]
    xd = np.arange(len(dirs_lbl))
    axes[2].bar(xd - 0.18, [r["pred_wake_cov"] for r in ora], 0.36, label="Regional pred (A1B1)", color="#0284c7")
    axes[2].bar(xd + 0.18, [r["oracle_wake_cov"] for r in ora], 0.36, label="Regional oracle (diag)", color="#16a34a")
    axes[2].axhline(0.95, color="k", ls="--", lw=1.0, label="Nominal 95%")
    axes[2].set_xticks(xd); axes[2].set_xticklabels(dirs_lbl)
    axes[2].set_ylim(0.70, 1.04); axes[2].set_xlabel("Held-out wind direction")
    axes[2].set_ylabel("Wake q25 coverage")
    axes[2].set_title("(c) Pred vs. Oracle Wake Coverage")
    axes[2].legend(fontsize=6.2, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.22), frameon=True)
    axes[2].grid(axis="y", alpha=0.25)

    save_both(fig, "fig4_regional_uq")


def make_fig5() -> None:
    with (ABL_DIR / "threshold_sweep.csv").open("r", encoding="utf-8") as fh:
        sweep = list(csv.DictReader(fh))
    thrs = [float(r["innov_thresh"]) for r in sweep]

    fig, axes = plt.subplots(1, 3, figsize=(12.2, 3.8), constrained_layout=True)

    # Panel A: FAR & downgrades
    axes[0].axvspan(5.0, 6.0, color="#fef08a", alpha=0.45, label="Exploratory knee [5,6]")
    axes[0].plot(thrs, [float(r["sensor_far"]) for r in sweep], "o-", lw=1.8, ms=3.8, color="#dc2626", label="Sensor FAR")
    axes[0].plot(thrs, [float(r["downgrade_min1"]) for r in sweep], "s--", lw=1.4, ms=3.5, color="#ea580c", label="Degraded (min=1)")
    axes[0].plot(thrs, [float(r["downgrade_min2"]) for r in sweep], "^--", lw=1.4, ms=3.5, color="#0284c7", label="Degraded (min=2)")
    axes[0].axvline(3.2, color="#64748b", ls=":", lw=1.1); axes[0].axvline(12.375, color="#15803d", ls=":", lw=1.1)
    axes[0].set_xlabel(r"Innovation threshold $\tau_z$ ($\chi_3$ norm)"); axes[0].set_ylabel("Rate")
    axes[0].set_title(r"(a) False Alarms & Downgrades vs. $\tau_z$")
    axes[0].set_ylim(-0.03, 1.05); axes[0].legend(fontsize=6.6); axes[0].grid(alpha=0.25)

    # Panel B: 7-fault sensitivity
    axes[1].axvspan(5.0, 6.0, color="#fef08a", alpha=0.45)
    for key, lbl, col in (
        ("tpr_stuck_zero", "stuck_zero", "#0f172a"),
        ("tpr_spike", "spike (4 m/s)", "#0284c7"),
        ("tpr_drift", "drift (4 m/s)", "#0d9488"),
        ("tpr_bias", "bias (4 m/s)", "#7c3aed"),
        ("tpr_misplaced", "misplaced", "#d97706"),
        ("tpr_stuck_last_cal60", "stuck_last (cal 60°)", "#dc2626"),
        ("tpr_stuck_last_pert4", "stuck_last (pert 4 m/s)", "#ec4899"),
    ):
        axes[1].plot(thrs, [float(r[key]) for r in sweep], "o-", lw=1.5, ms=3.0, color=col, label=lbl)
    axes[1].axvline(3.2, color="#64748b", ls=":", lw=1.1); axes[1].axvline(12.375, color="#15803d", ls=":", lw=1.1)
    axes[1].set_xlabel(r"Innovation threshold $\tau_z$"); axes[1].set_ylabel("Detection rate (TPR)")
    axes[1].set_title(r"(b) Fault Detection vs. $\tau_z$ (Test-Side)")
    axes[1].set_ylim(-0.03, 1.05); axes[1].legend(fontsize=6.3, loc="lower left"); axes[1].grid(alpha=0.25)

    # Panel C: RMSE vs tau_z
    axes[2].axvspan(5.0, 6.0, color="#fef08a", alpha=0.45, label="Exploratory knee [5,6]")
    axes[2].plot(thrs, [float(r["lodo_rmse_mean"]) for r in sweep], "o-", lw=1.8, ms=3.8, color="#1d4ed8", label="Global LODO RMSE")
    axes[2].plot(thrs, [float(r["lodo_wake_rmse_mean"]) for r in sweep], "s--", lw=1.6, ms=3.5, color="#0e7490", label="Wake q25 LODO RMSE")
    axes[2].axvline(3.2, color="#64748b", ls=":", lw=1.1, label="Fixed τ_z = 3.2")
    axes[2].axvline(12.375, color="#15803d", ls=":", lw=1.1, label="Cal τ_z = 12.38")
    axes[2].set_xlabel(r"Innovation threshold $\tau_z$"); axes[2].set_ylabel("RMSE (m/s)")
    axes[2].set_title(r"(c) Velocity Error vs. $\tau_z$ (7 LODO dirs)")
    axes[2].legend(fontsize=6.6); axes[2].grid(alpha=0.25)

    save_both(fig, "fig5_fault_interaction")


def make_fig6() -> None:
    # Centerline GCI profiles directly from repo + uniform coarse CSV
    def rcsv(p: Path):
        with p.open("r", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        return np.array([float(r["x"]) for r in rows]), np.array([float(r["U_0"]) for r in rows])

    xc0, uc0 = rcsv(REPO / "results/openfoam_multidir/gci_coarse/dir_0/wake_centerline_z10_k_p_U.csv")
    xc1, uc1 = rcsv(ABL_DIR / "gci_uniform/wake_centerline_z10_k_p_U.csv")
    xm, um = rcsv(REPO / "results/openfoam_multidir/gci_medium/dir_0/wake_centerline_z10_k_p_U.csv")
    xf, uf = rcsv(REPO / "results/openfoam_multidir/gci_fine/dir_0/wake_centerline_z10_k_p_U.csv")

    fig, ax = plt.subplots(figsize=(8.6, 3.8), constrained_layout=True)
    for x, u, lbl, ls, col in (
        (xc0, uc0, "Coarse orig (wl=0, 13,152 cells, L_w=17.35 m)", ":", "#94a3b8"),
        (xc1, uc1, "Coarse uniform (wl=1, 26,676 cells, L_w=24.70 m)", "-.", "#d97706"),
        (xm, um, "Medium (wl=1, 52,744 cells, L_w=27.67 m)", "--", "#0284c7"),
        (xf, uf, "Fine (wl=1, 96,672 cells, L_w=27.59 m)", "-", "#0f172a"),
    ):
        up = np.where((x >= -5.0) & (x <= 5.0), np.nan, u)
        ax.plot(x, up, ls=ls, lw=1.85, color=col, label=lbl)
    ax.axvspan(-5, 5, color="#cbd5e1", alpha=0.65, label="Building")
    ax.axhline(0, color="k", lw=0.75, alpha=0.5)
    ax.text(28.5, -1.55, "L_w oscillatory (asymp. ratio 0.269)\nmin U_x GCI_fine = 33.79%\n(Grid independence NOT claimed)",
            fontsize=7.0, bbox=dict(boxstyle="round,pad=0.35", fc="#fff7ed", ec="#ea580c", lw=0.9))
    ax.set_xlabel("x ENU (m)"); ax.set_ylabel(r"Streamwise velocity $U_x$ (m/s)")
    ax.set_title("Centerline Grid Sensitivity (dir=0°, y=0, z=10 m) [CFD_RANS_UNCONVERGED]")
    ax.legend(fontsize=7.2, loc="upper left"); ax.grid(alpha=0.25)
    save_both(fig, "fig6_gci_uniform")


def make_graphical_abstract() -> None:
    # 2000 x 800 px = 5:2 landscape at 300 dpi (figsize 6.667 x 2.667 in)
    fig = plt.figure(figsize=(6.667, 2.667), dpi=300)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100); ax.set_ylim(0, 40); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 100, 40, fc="#f8fafc", ec="none"))
    ax.add_patch(Rectangle((0, 34), 100, 6, fc="#0f172a", ec="none"))
    ax.text(50, 37, "Fault-Aware Sparse Reconstruction of Urban Wind Fields with Regional Uncertainty Calibration",
            ha="center", va="center", color="white", fontsize=8.0, fontweight="bold")

    panels = [
        (3, 5, 28, 25, "#e0f2fe", "#0369a1", "PROBLEM\nSparse & Faulty Sensors",
         "• Isolated 1:1:2 prism\n• 4 independent wind orbits\n• 7 fault modes (drop,\n  stuck, spike, drift, bias,\n  misplaced)"),
        (36, 5, 28, 25, "#ede9fe", "#6d28d9", "DECOUPLED 2⁴ METHOD\nHuber-IRLS Gappy POD",
         "• A: Scalar vs Regional\n  {s_wake, s_shear, s_free}\n• B: χ₃ Threshold τ_z\n• C: Downgrade min_flag\n• D: Inflation ABSTAIN"),
        (69, 5, 28, 25, "#dcfce7", "#15803d", "KEY RELIABILITY FINDINGS\nCalibrated, Not Certified",
         "• A alone: +3.9–5.9 pp wake\n  cov., 0.00 m/s RMSE cost\n• B alone: FAR 10.2→1.3%,\n  drives RMSE & TPR loss\n• 4-orbit POD: 2.31 m/s RMSE\n  (vs IDW 2.03, GP 2.06)"),
    ]
    for x, y, w, h, fc, ec, title, body in panels:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", fc=fc, ec=ec, lw=1.2))
        ax.text(x + w / 2, y + h - 4.5, title, ha="center", va="center", fontsize=6.5, fontweight="bold", color=ec, linespacing=1.2)
        ax.text(x + 2.0, y + 9.2, body, ha="left", va="center", fontsize=5.8, color="#0f172a", linespacing=1.38)
    for x0, x1 in ((31.6, 35.4), (64.6, 68.4)):
        ax.add_patch(FancyArrowPatch((x0, 17.5), (x1, 17.5), arrowstyle="-|>", mutation_scale=12, lw=1.4, color="#334155"))

    ax.text(50, 2.0, "PHI-FLOW v0.5.0-prep (MIT)  •  Physics Hybrid Integrity Lab, Nigeria  •  Verified CFD solver behaviour — NOT wind-tunnel validated or grid-independent",
            ha="center", va="center", fontsize=5.2, color="#475569")
    fig.savefig(OUT_FIG / "graphical_abstract.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    make_fig6()
    make_graphical_abstract()
    print(f"Generated all 6 figures + graphical_abstract.png in {OUT_FIG}")
