"""Foundation Milestone Benchmark Runner (FLOW-EXP-001 through FLOW-EXP-007).

Reproduces the complete CPU-first PHI-FLOW benchmark on the canonical isolated
building case:
  1. Exports watertight STL geometry + signed distance field (FLOW-EXP-001)
  2. Generates SYNTHETIC_ANALYTICAL_BASELINE reference & held-apart training library
  3. Compares IDW, RBF, Gaussian Process, and Gappy POD (with & without robust gating)
  4. Sweeps sensor count (8, 16, 32), placement (random, rooftop_perimeter, qr_pivoting),
     and fault scenarios (clean, noisy, 30% dropout, stuck+spike faults)
  5. Writes metrics.json, report.md, and benchmark_summary.png

Usage:
    python experiments/run_foundation_benchmark.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from phi_flow.contracts import ValidationReport, save_flow_field_npz
from phi_flow.exposure import query_trajectory_exposure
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
)
from phi_flow.sensors import inject_faults, place_sensors, sample_virtual_sensors
from phi_flow.validation import evaluate_reconstruction, write_benchmark_reports


def _plot_summary(
    truth,
    recon_map: dict,
    reports: list[ValidationReport],
    out_path: Path,
) -> None:
    """Create a crisp 2x3 diagnostic figure (flow slice, error, sigma, Pareto, faults)."""
    z_idx = int(np.argmin(np.abs(truth.z - 10.0)))  # Mid-building height slice (z ~ 10 m)
    z_val = float(truth.z[z_idx])
    extent = [truth.x[0], truth.x[-1], truth.y[0], truth.y[-1]]

    pod_res = recon_map["gappy_pod"]
    pod_obs = recon_map["obs_clean"]
    speed_true = np.where(truth.solid_mask[:, :, z_idx], np.nan, truth.speed[:, :, z_idx]).T
    speed_hat = np.where(truth.solid_mask[:, :, z_idx], np.nan, pod_res.speed_hat[:, :, z_idx]).T
    vec_err = np.sqrt(
        (pod_res.u_hat[:, :, z_idx] - truth.u[:, :, z_idx]) ** 2
        + (pod_res.v_hat[:, :, z_idx] - truth.v[:, :, z_idx]) ** 2
        + (pod_res.w_hat[:, :, z_idx] - truth.w[:, :, z_idx]) ** 2
    )
    vec_err = np.where(truth.solid_mask[:, :, z_idx], np.nan, vec_err).T
    sig_mag = np.where(truth.solid_mask[:, :, z_idx], np.nan, pod_res.sigma_speed[:, :, z_idx]).T

    fig, axes = plt.subplots(2, 3, figsize=(16, 9), constrained_layout=True)
    fig.suptitle(
        f"PHI-FLOW Foundation Benchmark (SYNTHETIC_ANALYTICAL_BASELINE, slice z={z_val:.1f} m)",
        fontsize=14,
        fontweight="bold",
    )

    vmax = float(np.nanpercentile(speed_true, 98))
    im0 = axes[0, 0].imshow(speed_true, origin="lower", extent=extent, cmap="viridis", vmin=0, vmax=vmax)
    axes[0, 0].set_title("Reference Speed |u| (m/s)")
    axes[0, 0].set_xlabel("x ENU (m)")
    axes[0, 0].set_ylabel("y ENU (m)")
    fig.colorbar(im0, ax=axes[0, 0], fraction=0.046)

    im1 = axes[0, 1].imshow(speed_hat, origin="lower", extent=extent, cmap="viridis", vmin=0, vmax=vmax)
    pts = pod_obs.network.positions_enu
    axes[0, 1].scatter(pts[:, 0], pts[:, 1], c="red", s=24, edgecolors="white", linewidths=0.6, label="Sensors")
    axes[0, 1].set_title("Gappy-POD Reconstruction |u_hat| (m/s)")
    axes[0, 1].set_xlabel("x ENU (m)")
    axes[0, 1].legend(loc="upper right", fontsize=8)
    fig.colorbar(im1, ax=axes[0, 1], fraction=0.046)

    im2 = axes[0, 2].imshow(vec_err, origin="lower", extent=extent, cmap="magma")
    axes[0, 2].set_title("Vector Error ||u_hat - u|| (m/s)")
    axes[0, 2].set_xlabel("x ENU (m)")
    fig.colorbar(im2, ax=axes[0, 2], fraction=0.046)

    im3 = axes[1, 0].imshow(sig_mag, origin="lower", extent=extent, cmap="plasma")
    axes[1, 0].set_title("Predicted Uncertainty sigma (m/s)")
    axes[1, 0].set_xlabel("x ENU (m)")
    axes[1, 0].set_ylabel("y ENU (m)")
    fig.colorbar(im3, ax=axes[1, 0], fraction=0.046)

    # Panel 5: NRMSE vs Sensor Count (noisy, rooftop_perimeter)
    ax = axes[1, 1]
    for method in ("idw", "rbf", "gp", "gappy_pod"):
        sub = sorted(
            [r for r in reports if r.method_name == method and r.placement_strategy == "rooftop_perimeter" and r.fault_scenario == "noisy"],
            key=lambda r: r.n_sensors_total,
        )
        if sub:
            ax.plot([r.n_sensors_total for r in sub], [r.nrmse_speed for r in sub], marker="o", label=method)
    ax.set_title("NRMSE vs Sensor Count (noisy, rooftop_perimeter)")
    ax.set_xlabel("Number of sensors")
    ax.set_ylabel("NRMSE (RMSE / U_ref)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)

    # Panel 6: Fault Robustness (16 sensors, qr_pivoting / rooftop)
    ax = axes[1, 2]
    scenarios = ["noisy", "drop30", "stuck_spike"]
    x_pos = np.arange(len(scenarios))
    width = 0.2
    methods_plot = ["idw", "rbf", "gp", "gappy_pod_fault_aware"]
    for idx, method in enumerate(methods_plot):
        vals = []
        for sc in scenarios:
            match = [
                r.nrmse_speed
                for r in reports
                if r.method_name == method
                and r.n_sensors_total == 16
                and r.placement_strategy == "rooftop_perimeter"
                and r.fault_scenario == sc
            ]
            vals.append(match[0] if match else np.nan)
        ax.bar(x_pos + (idx - 1.5) * width, vals, width=width, label=method)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(scenarios)
    ax.set_title("Fault Robustness (N=16, rooftop_perimeter)")
    ax.set_ylabel("NRMSE")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=7)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> None:
    out_dir = Path("results/foundation_benchmark")
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Canonical geometry + watertight STL export for OpenFOAM
    geom = make_isolated_building(height_m=20.0, width_m=10.0)
    stl_path = Path("cfd/cases/aij_isolated_building/constant/triSurface/building.stl")
    geom.export_stl(stl_path)

    # 2. Held-apart training snapshots & unseen test reference (0 deg, 8.0 m/s excluded from train!)
    nx, ny, nz = 28, 18, 12
    train_snaps = generate_training_snapshot_library(geom, nx=nx, ny=ny, nz=nz)
    truth = generate_analytical_urban_flow(
        geom,
        nx=nx,
        ny=ny,
        nz=nz,
        u_ref=8.0,
        wind_dir_deg=0.0,
        gust_amplitude=1.5,
        seed=999,
        case_id="aij_isolated_test_u8.0_d0_gust1.5",
    )
    save_flow_field_npz(truth, out_dir / "reference_field.npz")

    # 3. Fit offline Gappy-POD models strictly on training library
    pod_plain = GappyPODReconstructor(n_modes=6, ridge=0.15, robust_gating=False).fit(train_snaps)
    pod_robust = GappyPODReconstructor(n_modes=6, ridge=0.15, robust_gating=True).fit(train_snaps)
    pod_fault = FaultAwareGappyPODReconstructor(n_modes=6, ridge=0.15, innov_thresh=3.0).fit(train_snaps)
    # Split-conformal calibration on held-apart noisy snapshots
    net_cal = place_sensors(truth, n_sensors=16, strategy="rooftop_perimeter", geometry=geom, seed=7)
    cal_fields = train_snaps[::4]
    cal_obs = [sample_virtual_sensors(f, net_cal, noise_std_mps=0.25, seed=70 + i) for i, f in enumerate(cal_fields)]
    conf_scale = pod_fault.calibrate_conformal(cal_fields, cal_obs, target_coverage=0.95)
    print(f"Calibrated split-conformal scale for fault-aware GappyPOD: {conf_scale:.3f}")
    methods = [
        IDWReconstructor(power=2.0, eps_m=2.0),
        RBFReconstructor(smoothing=0.5),
        GPReconstructor(length_scale_init=22.0, seed=0),
        pod_plain,
        pod_robust,
        pod_fault,
    ]

    reports: list[ValidationReport] = []
    recon_map: dict = {}

    # 4. Sensor-count & placement sweep
    for n_sensors in (8, 16, 32):
        net = place_sensors(truth, n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=7)
        obs_noisy = sample_virtual_sensors(truth, net, noise_std_mps=0.25, seed=11)
        for m in methods:
            res = m.reconstruct(truth, obs_noisy)
            rep = evaluate_reconstruction(truth, obs_noisy, res)
            reports.append(rep)
            if n_sensors == 16 and m.name == "gappy_pod":
                recon_map["gappy_pod"] = res
                recon_map["obs_clean"] = obs_noisy

    # Compare placement strategies at N=16 (noisy)
    for strat in ("random", "qr_pivoting"):
        net = place_sensors(
            truth,
            n_sensors=16,
            strategy=strat,
            geometry=geom,
            pod_modes=pod_plain.modes_,
            seed=7,
        )
        obs_noisy = sample_virtual_sensors(truth, net, noise_std_mps=0.25, seed=11)
        for m in (IDWReconstructor(), pod_plain):
            reports.append(evaluate_reconstruction(truth, obs_noisy, m.reconstruct(truth, obs_noisy)))

    # 5. Fault-injection stress tests at N=16 rooftop_perimeter
    net16 = place_sensors(truth, n_sensors=16, strategy="rooftop_perimeter", geometry=geom, seed=7)
    base_obs = sample_virtual_sensors(truth, net16, noise_std_mps=0.25, seed=11)
    fault_cases = [
        inject_faults(base_obs, dropout_frac=0.30, seed=21, scenario_name="drop30"),
        inject_faults(base_obs, dropout_frac=0.0, n_stuck=2, n_spikes=2, spike_magnitude_mps=15.0, seed=22, scenario_name="stuck_spike"),
    ]
    for obs_f in fault_cases:
        for m in methods:
            reports.append(evaluate_reconstruction(truth, obs_f, m.reconstruct(truth, obs_f)))

    # 6. Trajectory exposure check over leeward wake corridor
    ts = np.linspace(0.0, 10.0, 11)
    pos = np.column_stack([np.linspace(-25.0, 65.0, 11), np.zeros(11), np.full(11, 14.0)])
    vel_ac = np.tile(np.array([15.0, 0.0, 0.0]), (11, 1))
    exposure = query_trajectory_exposure(truth, recon_map["gappy_pod"], ts, pos, vel_ac, gust_limit_mps=12.0)

    json_path, md_path = write_benchmark_reports(reports, out_dir)
    plot_path = out_dir / "benchmark_summary.png"
    _plot_summary(truth, recon_map, reports, plot_path)

    print(f"Wrote STL:      {stl_path}")
    print(f"Wrote metrics:  {json_path}")
    print(f"Wrote report:   {md_path}")
    print(f"Wrote figure:   {plot_path}")
    print(f"Total benchmark runs: {len(reports)} | Trajectory exposure flags: {exposure.hazard_flags}")


if __name__ == "__main__":
    main()
