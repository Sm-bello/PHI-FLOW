"""PHI-FLOW v0.5-prep — Headline 4-Orbit Symmetry-Aware Hold-Out Benchmark.

Because the isolated 1:1:2 prism sits in a symmetric square domain [-100,100]^2 x [0,100] m,
diagonal mirror reflection (x,y)->(y,x), (u,v)->(v,u) maps theta <-> 90-theta:
  - Orbit 0: {0°, 90°}   (mirror RMSE = 0.0150 m/s, 0.16% U_ref)
  - Orbit 1: {15°, 75°}  (mirror RMSE = 0.0265 m/s, 0.29% U_ref)
  - Orbit 2: {30°, 60°}  (mirror RMSE = 0.0130 m/s, 0.14% U_ref)
  - Orbit 3: {45°}       (self-symmetric)

Only 4 independent flow solutions exist! In naive 7-direction LODO, holding out 0°
leaves its mirror twin 90° inside the POD fit set. This script holds out the ENTIRE
symmetry orbit so neither the test direction nor its mirror twin appears in `fit` or `cal`.

Data-source label: CFD_RANS_UNCONVERGED (p_init > 1e-4 at endTime=450-550; no probe-drift log).
No tuning on test data. Conformal calibration is empirical and marginal/region-stratified —
NOT guaranteed under distribution shift and NOT certified.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.run_phase1_phase2_phase3 import load_cfd_directions
from phi_flow.contracts import ValidityFlag
from phi_flow.geometry import make_isolated_building
from phi_flow.reconstruction import (
    FaultAwareGappyPODReconstructor,
    GappyPODReconstructor,
    GPReconstructor,
    IDWReconstructor,
    RBFReconstructor,
)
from phi_flow.sensors import place_sensors, sample_virtual_sensors
from phi_flow.validation import (
    assert_no_snapshot_leakage,
    bootstrap_summary,
    compute_region_coverage,
    evaluate_reconstruction,
)

ORBITS: list[tuple[str, tuple[int, ...]]] = [
    ("orbit_0_90", (0, 90)),
    ("orbit_15_75", (15, 75)),
    ("orbit_30_60", (30, 60)),
    ("orbit_45", (45,)),
]


def main() -> None:
    cfd_root = Path("results/openfoam_multidir/quadrant")
    out_dir = Path("results/cfd_orbit_holdout")
    out_dir.mkdir(parents=True, exist_ok=True)
    geom = make_isolated_building(20.0, 10.0)
    by_dir = dict(load_cfd_directions(cfd_root))

    n_sensors = 16
    noise_std = 0.25
    n_cal_draws = 10
    rows: list[dict] = []

    for test_o_idx, (test_name, test_dirs) in enumerate(ORBITS):
        cal_o_idx = (test_o_idx + 1) % len(ORBITS)
        cal_name, cal_dirs = ORBITS[cal_o_idx]
        # Representative canonical angle from each orbit (0, 15, 30, 45)
        fit_fields = [
            by_dir[dirs[0]]
            for oi, (_, dirs) in enumerate(ORBITS)
            if oi not in (test_o_idx, cal_o_idx)
        ]
        cal_ff = by_dir[cal_dirs[0]]
        test_ff_list = [by_dir[d] for d in test_dirs]

        # Ensure zero leakage across entire orbit (including mirror twins!)
        assert_no_snapshot_leakage(fit_fields, test_ff_list + [cal_ff])
        assert_no_snapshot_leakage([cal_ff], test_ff_list)

        n_modes = min(2, len(fit_fields))  # 2 independent orbits remain in fit!
        # Evaluate on every angle in the held-out orbit
        for test_deg in test_dirs:
            test_ff = by_dir[test_deg]
            net = place_sensors(test_ff, n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=42)
            obs_test = sample_virtual_sensors(test_ff, net, noise_std_mps=noise_std, seed=100 + test_deg)
            cal_f_rep = [cal_ff] * n_cal_draws
            cal_o_rep = [sample_virtual_sensors(cal_ff, net, noise_std_mps=noise_std, seed=300 + 10 * test_deg + k) for k in range(n_cal_draws)]

            pod_plain = GappyPODReconstructor(n_modes=n_modes, ridge=0.15).fit(fit_fields)
            fa_scalar_fix = FaultAwareGappyPODReconstructor(
                n_modes=n_modes, ridge=0.15, innov_thresh=3.2, min_flagged_for_degraded=2, abstain_on_mult=False
            ).fit(fit_fields)
            fa_scalar_fix.calibrate_conformal(cal_f_rep, cal_o_rep, target_coverage=0.95)

            fa_reg_fix = FaultAwareGappyPODReconstructor(
                n_modes=n_modes, ridge=0.15, innov_thresh=3.2, min_flagged_for_degraded=2, abstain_on_mult=False
            ).fit(fit_fields)
            info_reg = fa_reg_fix.calibrate_regional_and_threshold(cal_f_rep, cal_o_rep, target_coverage=0.95, sensor_alpha=0.01)
            fa_reg_fix.innov_thresh = 3.2  # isolate regional scaling vs cal threshold

            fa_reg_cal = FaultAwareGappyPODReconstructor(
                n_modes=n_modes, ridge=0.15, innov_thresh=3.2, min_flagged_for_degraded=2, abstain_on_mult=False
            ).fit(fit_fields)
            fa_reg_cal.calibrate_regional_and_threshold(cal_f_rep, cal_o_rep, target_coverage=0.95, sensor_alpha=0.01)

            models = [
                ("idw", IDWReconstructor()),
                ("rbf", RBFReconstructor()),
                ("gp", GPReconstructor(seed=42)),
                ("gappy_pod", pod_plain),
                ("fa_pod_scalar_fix32", fa_scalar_fix),
                ("fa_pod_reg_fix32", fa_reg_fix),
                ("fa_pod_reg_cal", fa_reg_cal),
            ]
            for label, mdl in models:
                res = mdl.reconstruct(test_ff, obs_test)
                rep = evaluate_reconstruction(test_ff, obs_test, res)
                rc = compute_region_coverage(test_ff, obs_test, res, nominal=0.95)
                rows.append(
                    {
                        "orbit": test_name,
                        "cal_orbit": cal_name,
                        "test_dir": test_deg,
                        "method": label,
                        "rmse": round(rep.rmse_speed, 4),
                        "wake_rmse": round(rep.region_rmse["wake_low_speed_q25"], 4),
                        "picp_95": round(rep.picp_95, 4),
                        "wake_cov95": round(rc["wake_low_speed_q25"], 4),
                        "shear_cov95": round(rc["mid_shear_layer"], 4),
                        "free_cov95": round(rc["freestream_high_q75"], 4),
                        "mpiw_95": round(rep.mpiw_95, 4),
                        "nll": round(rep.gaussian_nll, 4),
                        "latency_ms": round(rep.latency_ms, 2),
                        "n_flagged": int(res.notes.get("n_flagged_faults", 0)),
                        "validity_flag": res.validity_flag.value,
                        "cal_innov_thresh": round(float(info_reg["innov_thresh"]), 3) if label == "fa_pod_reg_cal" else (3.2 if "fix32" in label else None),
                    }
                )

    methods = ["idw", "rbf", "gp", "gappy_pod", "fa_pod_scalar_fix32", "fa_pod_reg_fix32", "fa_pod_reg_cal"]
    summary = {}
    for m in methods:
        mr = [r for r in rows if r["method"] == m]
        # Report orbit-level averages (4 independent units, not 7!)
        orbit_means = {}
        for k in ("rmse", "wake_rmse", "picp_95", "wake_cov95", "shear_cov95", "free_cov95", "mpiw_95", "nll", "latency_ms"):
            vals_per_orbit = [float(np.mean([r[k] for r in mr if r["orbit"] == on])) for on, _ in ORBITS]
            orbit_means[k] = round(float(np.mean(vals_per_orbit)), 4)
            orbit_means[f"{k}_min_orbit"] = round(float(np.min(vals_per_orbit)), 4)
            orbit_means[f"{k}_max_orbit"] = round(float(np.max(vals_per_orbit)), 4)
        orbit_means["abstain_count"] = int(sum(1 for r in mr if r["validity_flag"] == ValidityFlag.ABSTAIN.value))
        orbit_means["n_test_evals"] = len(mr)
        summary[m] = orbit_means

    payload = {
        "data_source": "CFD_RANS_UNCONVERGED",
        "protocol": "4-orbit symmetry-aware hold-out (no mirror twins in fit or cal; n_fit_orbits=2, n_cal_orbits=1, n_test_orbits=1)",
        "n_independent_orbits": 4,
        "summary_orbit_mean": summary,
        "rows": rows,
    }
    (out_dir / "metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    md = [
        "# PHI-FLOW `v0.5-prep` — Headline 4-Orbit Symmetry-Aware Hold-Out (`CFD_RANS_UNCONVERGED`)",
        "",
        "> Diagonal mirror symmetry (`θ ↔ 90°−θ`) reduces the 7 CFD directions to **4 independent flow orbits**: `{0°,90°}`, `{15°,75°}`, `{30°,60°}`, `{45°}`.",
        "> Both twins of the held-out orbit are excluded from `fit` and `cal` (only 2 independent orbits remain in `fit`; `n_modes=2`).",
        "> Coverage is **empirical and marginal/region-stratified** — NOT guaranteed under distribution shift, NOT certified.",
        "",
        "| Method | RMSE (m/s) [min, max] | Wake RMSE | PICP@95 | Wake q25 Cov | Shear Cov | Free Cov | MPIW@95 | NLL | ABSTAIN |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for m in methods:
        s = summary[m]
        md.append(
            f"| `{m}` | {s['rmse']:.3f} [{s['rmse_min_orbit']:.3f}, {s['rmse_max_orbit']:.3f}] | {s['wake_rmse']:.3f} "
            f"| {s['picp_95']:.3f} | **{s['wake_cov95']:.3f}** | {s['shear_cov95']:.3f} | {s['free_cov95']:.3f} "
            f"| {s['mpiw_95']:.3f} | {s['nll']:.3f} | {s['abstain_count']}/{s['n_test_evals']} |"
        )
    (out_dir / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
