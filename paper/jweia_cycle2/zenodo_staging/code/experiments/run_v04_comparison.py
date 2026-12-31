"""PHI-FLOW v0.4.0 — Honest A/B Comparison vs v0.3.0 on identical CFD_RANS 7-dir dataset.

Strictly NO tuning on test data:
  - v0.3.0 baseline: scalar split-conformal + fixed innov_thresh=3.2 + min_flagged_for_degraded=1
  - v0.4.0 candidate: region-conditional (wake/shear/freestream, predicted-speed quantiles)
    split-conformal + cal-set innov_thresh (99th percentile on cal direction) + min_flagged=2

Reports every metric side-by-side, including any metric that got worse or traded off.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from experiments.run_phase1_phase2_phase3 import load_cfd_directions
from phi_flow.geometry import make_isolated_building
from phi_flow.reconstruction import FaultAwareGappyPODReconstructor
from phi_flow.sensors import inject_typed_faults, place_sensors, sample_virtual_sensors
from phi_flow.validation import (
    assert_no_snapshot_leakage,
    bootstrap_summary,
    compute_region_coverage,
    evaluate_reconstruction,
)


def main() -> None:
    cfd_root = Path("results/openfoam_multidir/quadrant")
    out_dir = Path("results/cfd_v04_ablation")
    out_dir.mkdir(parents=True, exist_ok=True)
    geom = make_isolated_building(20.0, 10.0)
    loaded = load_cfd_directions(cfd_root)
    n_dir = len(loaded)
    n_sensors = 16
    noise_std = 0.25

    variants = ("v03_scalar_fixed", "v04_regional_cal")
    lodo: dict[str, list[dict]] = {v: [] for v in variants}

    for test_idx in range(n_dir):
        test_deg, test_ff = loaded[test_idx]
        cal_idx = (test_idx + 1) % n_dir
        cal_deg, cal_ff = loaded[cal_idx]
        fit_fields = [ff for i, (_, ff) in enumerate(loaded) if i not in (test_idx, cal_idx)]
        assert_no_snapshot_leakage(fit_fields, [test_ff])
        assert_no_snapshot_leakage(fit_fields, [cal_ff])
        assert_no_snapshot_leakage([cal_ff], [test_ff])

        net = place_sensors(test_ff, n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=42)
        obs_test = sample_virtual_sensors(test_ff, net, noise_std_mps=noise_std, seed=100 + test_idx)
        obs_cal = sample_virtual_sensors(cal_ff, net, noise_std_mps=noise_std, seed=200 + test_idx)
        n_modes = min(4, len(fit_fields) - 1)

        m03 = FaultAwareGappyPODReconstructor(n_modes=n_modes, ridge=0.15, innov_thresh=3.2, min_flagged_for_degraded=1).fit(fit_fields)
        s03 = m03.calibrate_conformal([cal_ff], [obs_cal], target_coverage=0.95)
        r03 = m03.reconstruct(test_ff, obs_test)
        rep03 = evaluate_reconstruction(test_ff, obs_test, r03)
        rc03 = compute_region_coverage(test_ff, obs_test, r03, nominal=0.95)
        lodo["v03_scalar_fixed"].append(
            {
                "test_dir": test_deg,
                "rmse": rep03.rmse_speed,
                "picp_95": rep03.picp_95,
                "mpiw_95": rep03.mpiw_95,
                "wake_cov95": rc03["wake_low_speed_q25"],
                "shear_cov95": rc03["mid_shear_layer"],
                "free_cov95": rc03["freestream_high_q75"],
                "cal_info": {"raw_scale": round(s03, 3), "innov_thresh": 3.2},
            }
        )

        m04 = FaultAwareGappyPODReconstructor(n_modes=n_modes, ridge=0.15, innov_thresh=3.2, min_flagged_for_degraded=2).fit(fit_fields)
        # Use 20 noisy calibration draws of the HELD-OUT cal direction (still never test!)
        cal_fields_rep = [cal_ff] * 10
        cal_obs_rep = [sample_virtual_sensors(cal_ff, net, noise_std_mps=noise_std, seed=300 + 10 * test_idx + k) for k in range(10)]
        info04 = m04.calibrate_regional_and_threshold(cal_fields_rep, cal_obs_rep, target_coverage=0.95, sensor_alpha=0.01)
        r04 = m04.reconstruct(test_ff, obs_test)
        rep04 = evaluate_reconstruction(test_ff, obs_test, r04)
        rc04 = compute_region_coverage(test_ff, obs_test, r04, nominal=0.95)
        lodo["v04_regional_cal"].append(
            {
                "test_dir": test_deg,
                "rmse": rep04.rmse_speed,
                "picp_95": rep04.picp_95,
                "mpiw_95": rep04.mpiw_95,
                "wake_cov95": rc04["wake_low_speed_q25"],
                "shear_cov95": rc04["mid_shear_layer"],
                "free_cov95": rc04["freestream_high_q75"],
                "cal_info": {k: round(float(v), 3) for k, v in info04.items()},
            }
        )

    # 200-seed MC on held-out dir=45 deg comparing FAR, downgrade rate & fault TPR
    t_pos = next((i for i, (d, _) in enumerate(loaded) if d == 45), n_dir // 2)
    c_pos = (t_pos + 1) % n_dir
    mc_test = loaded[t_pos][1]
    mc_cal = loaded[c_pos][1]
    mc_fit = [ff for i, (_, ff) in enumerate(loaded) if i not in (t_pos, c_pos)]
    assert_no_snapshot_leakage(mc_fit, [mc_test, mc_cal])

    n_modes = min(4, len(mc_fit) - 1)
    net_cal = place_sensors(mc_cal, n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=0)
    cal_f_rep = [mc_cal] * 10
    cal_o_rep = [sample_virtual_sensors(mc_cal, net_cal, noise_std_mps=noise_std, seed=900 + k) for k in range(10)]

    mc03 = FaultAwareGappyPODReconstructor(n_modes=n_modes, ridge=0.15, innov_thresh=3.2, min_flagged_for_degraded=1).fit(mc_fit)
    mc03.calibrate_conformal([mc_cal], [cal_o_rep[0]], target_coverage=0.95)
    mc04 = FaultAwareGappyPODReconstructor(n_modes=n_modes, ridge=0.15, innov_thresh=3.2, min_flagged_for_degraded=2).fit(mc_fit)
    cal_summary_04 = mc04.calibrate_regional_and_threshold(cal_f_rep, cal_o_rep, target_coverage=0.95, sensor_alpha=0.01)

    mc_stats: dict[str, dict] = {}
    for label, mdl in (("v03_scalar_fixed", mc03), ("v04_regional_cal", mc04)):
        far_s, deg_sys, wake_covs, rmses, covs = [], [], [], [], []
        for s in range(200):
            ns = place_sensors(mc_test, n_sensors=n_sensors, strategy="random", geometry=geom, seed=1000 + s)
            ob = sample_virtual_sensors(mc_test, ns, noise_std_mps=noise_std, seed=2000 + s)
            res = mdl.reconstruct(mc_test, ob)
            rep = evaluate_reconstruction(mc_test, ob, res)
            rc = compute_region_coverage(mc_test, ob, res, nominal=0.95)
            rmses.append(rep.rmse_speed)
            covs.append(rep.picp_95)
            wake_covs.append(rc["wake_low_speed_q25"])
            far_s.append(float(res.notes.get("n_flagged_faults", 0)) / n_sensors)
            deg_sys.append(1.0 if res.validity_flag.value != "VALID" else 0.0)
        mc_stats[label] = {
            "rmse": bootstrap_summary(rmses),
            "picp_95": bootstrap_summary(covs),
            "wake_cov95": bootstrap_summary(wake_covs),
            "sensor_far": float(np.mean(far_s)),
            "system_downgrade_rate": float(np.mean(deg_sys)),
        }

    # Fault detection trade-off (50 trials, 2 faulty sensors)
    ft_table: dict[str, dict] = {}
    for ft, mag in (("stuck_zero", 0.0), ("stuck_last", 4.0), ("spike", 4.0), ("drift", 4.0), ("bias", 4.0), ("misplaced", 0.0)):
        ft_table[ft] = {}
        for label, mdl in (("v03_scalar_fixed", mc03), ("v04_regional_cal", mc04)):
            tp = fn = 0
            for t in range(50):
                ns = place_sensors(mc_test, n_sensors=n_sensors, strategy="random", geometry=geom, seed=5000 + t)
                base = sample_virtual_sensors(mc_test, ns, noise_std_mps=noise_std, seed=6000 + t)
                stale = sample_virtual_sensors(mc_cal, ns, noise_std_mps=noise_std, seed=7000 + t).values
                obf, subs = inject_typed_faults(base, fault_type=ft, count=2, magnitude=mag, seed=8000 + t, truth_field=mc_test, last_values=stale)
                rf = mdl.reconstruct(mc_test, obf)
                for st, dg in zip(subs, rf.notes["sensor_diagnostics"]):
                    if st != "none":
                        if dg["flagged"]:
                            tp += 1
                        else:
                            fn += 1
            ft_table[ft][label] = float(tp / max(tp + fn, 1))

    # Plot comparison
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), constrained_layout=True)
    fig.suptitle("PHI-FLOW v0.4.0 vs v0.3.0 [CFD_RANS] — Honest Regional UQ & FAR Ablation", fontweight="bold")
    cats = ["Marginal", "Wake q25", "Shear", "Freestream"]
    kmap = ["picp_95", "wake_cov95", "shear_cov95", "free_cov95"]
    v03_m = [float(np.mean([r[k] for r in lodo["v03_scalar_fixed"]])) for k in kmap]
    v04_m = [float(np.mean([r[k] for r in lodo["v04_regional_cal"]])) for k in kmap]
    x = np.arange(len(cats))
    axes[0].bar(x - 0.18, v03_m, 0.36, label="v0.3 scalar", color="#94a3b8")
    axes[0].bar(x + 0.18, v04_m, 0.36, label="v0.4 regional", color="#0284c7")
    axes[0].axhline(0.95, color="k", ls="--", lw=1.2, label="Nominal 95%")
    axes[0].set_xticks(x); axes[0].set_xticklabels(cats); axes[0].set_ylim(0.75, 1.03)
    axes[0].set_ylabel("Empirical 95% coverage"); axes[0].set_title("LODO Coverage by Region"); axes[0].legend(fontsize=8); axes[0].grid(axis="y", alpha=0.3)

    fcats = list(ft_table.keys())
    xf = np.arange(len(fcats))
    axes[1].bar(xf - 0.18, [ft_table[k]["v03_scalar_fixed"] for k in fcats], 0.36, label="v0.3 (thr=3.2)", color="#94a3b8")
    axes[1].bar(xf + 0.18, [ft_table[k]["v04_regional_cal"] for k in fcats], 0.36, label="v0.4 (cal thr)", color="#16a34a")
    axes[1].set_xticks(xf); axes[1].set_xticklabels(fcats, rotation=20, fontsize=8); axes[1].set_ylim(0, 1.08)
    axes[1].set_ylabel("Detection rate (TPR)"); axes[1].set_title("Fault Detection Trade-off"); axes[1].legend(fontsize=8); axes[1].grid(axis="y", alpha=0.3)
    fig.savefig(out_dir / "v04_ablation.png", dpi=150)
    plt.close(fig)

    summary = {
        "data_source": "CFD_RANS",
        "cal_summary_v04_mc": {k: round(float(v), 3) for k, v in cal_summary_04.items()},
        "lodo": {v: {k: bootstrap_summary([r[k] for r in rows]) for k in ("rmse", "picp_95", "mpiw_95", "wake_cov95", "shear_cov95", "free_cov95")} for v, rows in lodo.items()},
        "mc_200_fault_free": mc_stats,
        "fault_detection_tpr": ft_table,
    }
    (out_dir / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md = [
        "# PHI-FLOW v0.4.0 vs v0.3.0 — Regional Conformal UQ & Calibrated Threshold Ablation (`CFD_RANS`)",
        "",
        "> Calibrated strictly on held-out calibration direction (`cal != test`, `cal not in fit`). No tuning on test data.",
        "> Coverage is **marginal/region-conditional calibrated**, NOT guaranteed under distribution shift, NOT certified.",
        "",
        "## 1. LODO Regional 95% Coverage (7 held-out CFD directions)",
        "| Variant | RMSE | Marginal PICP@95 | Wake q25 | Shear | Freestream | MPIW@95 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for v in variants:
        lv = summary["lodo"][v]
        md.append(
            f"| `{v}` | {lv['rmse']['mean']:.3f} | {lv['picp_95']['mean']:.3f} | **{lv['wake_cov95']['mean']:.3f}** | "
            f"{lv['shear_cov95']['mean']:.3f} | {lv['free_cov95']['mean']:.3f} | {lv['mpiw_95']['mean']:.3f} |"
        )
    md.extend(
        [
            "",
            "## 2. Fault-Free 200-Seed Monte Carlo False Alarms (`dir=45°`)",
            "| Variant | Calibrated `innov_thresh` | Sensor-level FAR | System Downgrade Rate | Wake Cov@95 |",
            "|---|---:|---:|---:|---:|",
            f"| `v03_scalar_fixed` | 3.200 | {mc_stats['v03_scalar_fixed']['sensor_far']:.1%} | {mc_stats['v03_scalar_fixed']['system_downgrade_rate']:.1%} | {mc_stats['v03_scalar_fixed']['wake_cov95']['mean']:.3f} |",
            f"| `v04_regional_cal` | {cal_summary_04['innov_thresh']:.3f} | **{mc_stats['v04_regional_cal']['sensor_far']:.1%}** | **{mc_stats['v04_regional_cal']['system_downgrade_rate']:.1%}** | **{mc_stats['v04_regional_cal']['wake_cov95']['mean']:.3f}** |",
            "",
            "## 3. Fault Detection Trade-off (TPR, 50 trials/type, `dir=45°`)",
            "| Fault | `v03_scalar_fixed` | `v04_regional_cal` |",
            "|---|---:|---:|",
        ]
    )
    for ft in fcats:
        md.append(f"| `{ft}` | {ft_table[ft]['v03_scalar_fixed']:.1%} | {ft_table[ft]['v04_regional_cal']:.1%} |")
    (out_dir / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
