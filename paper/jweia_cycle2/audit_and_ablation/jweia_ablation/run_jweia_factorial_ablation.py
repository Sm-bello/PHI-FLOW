"""Controlled 2^4 Factorial Ablation & Diagnostics for JWEIA Manuscript Gate 1.

Reads the immutable PHI-FLOW v0.4.0 source and CFD_RANS 7-direction CSVs
READ-ONLY (does NOT modify any file inside the PHI-FLOW repository or tag).
Writes all raw outputs, JSON/CSV tables, and figures strictly into
`OUT_DIR` (this artifact subfolder).

Factors (strictly orthogonal binary 2^4 = 16 configurations):
  A: scaling        -> 0 = scalar conformal, 1 = regional (pred_spd q25/q75)
  B: innov_thresh   -> 0 = fixed 3.200,      1 = cal-set 1.10*q99 (alpha=0.01)
  C: min_flag       -> 0 = 1 flagged->DEGR,  1 = 2 flagged->DEGR
  D: abstain_mult   -> 0 = adaptive>=2.2 ON, 1 = adaptive>=2.2 OFF

All 16 cells hold n_cal_draws=10 constant (eliminating the hidden 1-vs-10 draw
nuisance present in v0.4.0's run_v04_comparison.py). Separate side-studies test:
  1. n_cal_draws = 1 vs 10 (scalar & regional)
  2. pred_spd vs true_spd (oracle diagnostic) regional classification confusion matrix
  3. Per-direction (all 7 angles) coverage & calibration variability
  4. Threshold sensitivity sweep (FAR / downgrade / 7-fault TPR / LODO RMSE vs tau_z)
  5. Diagnostic temporal zero-variance guard on `stuck_last`
"""

from __future__ import annotations

import csv
import itertools
import json
import os
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.spatial import cKDTree

REPO_ROOT = Path(r"C:\Users\User\Desktop\COMPLETED_PROJECTS\PHI-FLOW")
sys.path.insert(0, str(REPO_ROOT / "src"))

from phi_flow.contracts import FlowField, SensorObservation, ValidityFlag
from phi_flow.geometry import make_isolated_building
from phi_flow.reconstruction import FaultAwareGappyPODReconstructor, _filter_active_sensors, _finalize_result
from phi_flow.reference import load_openfoam_sample_csv
from phi_flow.sensors import inject_typed_faults, place_sensors, sample_virtual_sensors
from phi_flow.validation import (
    assert_no_snapshot_leakage,
    bootstrap_summary,
    compute_region_coverage,
    evaluate_reconstruction,
)

OUT_DIR = Path(__file__).resolve().parent
CFD_ROOT = REPO_ROOT / "results" / "openfoam_multidir" / "quadrant"


def load_cfd_directions(cfd_root: Path) -> list[tuple[int, FlowField]]:
    geom = make_isolated_building(20.0, 10.0)
    dirs = sorted(int(p.name.split("_")[1]) for p in cfd_root.iterdir() if p.is_dir() and p.name.startswith("dir_"))
    out: list[tuple[int, FlowField]] = []
    for d in dirs:
        csv_p = cfd_root / f"dir_{d}" / "enu_grid_3d_k_p_U.csv"
        if not csv_p.exists():
            continue
        ff = load_openfoam_sample_csv(
            csv_p,
            geometry=geom,
            case_id=f"openfoam_v2406_dir_{d}deg",
            source_type="CFD_RANS",
            boundary_conditions={"wind_dir_deg_toward": d, "u_ref_mps": 8.0, "z_ref_m": 20.0},
            mesh_info={"cells": 52744, "domain_m": "[-100,100]^2 x [0,100]", "wake_refinement_level": 1},
        )
        out.append((d, ff))
    return out


class ControlledFAPOD(FaultAwareGappyPODReconstructor):
    """Exact copy of v0.4.0 reconstruct logic with orthogonal control over Factor D."""

    def __init__(self, *args, abstain_on_mult: bool = True, oracle_regional: bool = False, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.abstain_on_mult = abstain_on_mult
        self.oracle_regional = oracle_regional

    def calibrate_oracle_regional(
        self,
        cal_fields: list[FlowField],
        cal_obs: list[SensorObservation],
        target_coverage: float = 0.95,
    ) -> dict[str, float]:
        """Diagnostic-only upper bound partitioning calibration voxels by TRUE speed."""
        z_nom = 1.9600 if target_coverage >= 0.94 else 1.6449
        prev_thr = self.innov_thresh
        self.regional_scales_ = None
        self.conformal_scale = 1.0
        self.innov_thresh = 1e6
        t_spd_all, err_all, sig_all = [], [], []
        for fld, ob in zip(cal_fields, cal_obs):
            res = self.reconstruct(fld, ob)
            m = fld.fluid_mask
            ts = fld.speed[m]
            t_spd_all.append(np.concatenate([ts, ts, ts]))
            err_all.append(np.concatenate([np.abs(res.u_hat[m] - fld.u[m]), np.abs(res.v_hat[m] - fld.v[m]), np.abs(res.w_hat[m] - fld.w[m])]))
            sig_all.append(np.maximum(np.concatenate([res.sigma_u[m], res.sigma_v[m], res.sigma_w[m]]), 1e-4))
        t_spd = np.concatenate(t_spd_all)
        err = np.concatenate(err_all)
        sig = np.concatenate(sig_all)
        q25, q75 = float(np.percentile(t_spd, 25)), float(np.percentile(t_spd, 75))
        self.regional_q_edges_ = (q25, q75)
        reg = {}
        for name, rm in (("wake_low_speed_q25", t_spd <= q25), ("mid_shear_layer", (t_spd > q25) & (t_spd < q75)), ("freestream_high_q75", t_spd >= q75)):
            sc = err[rm] / (z_nom * sig[rm])
            ql = min(1.0, np.ceil((len(sc) + 1) * target_coverage) / max(len(sc), 1))
            reg[name] = float(max(0.05, np.quantile(sc, ql)))
        self.regional_scales_ = reg
        self.innov_thresh = prev_thr
        return reg

    def reconstruct_controlled(self, template: FlowField, obs: SensorObservation):
        """Run exact v0.4.0 reconstruct(), then enforce orthogonal Factor D & optional oracle mask."""
        res = super().reconstruct(template, obs)
        if self.oracle_regional and self.regional_scales_ is not None and self.regional_q_edges_ is not None:
            # Diagnostic only: re-apply calibrated scales using TRUE speed quantiles to isolate misclassification cost
            fluid = template.fluid_mask
            n_f = int(fluid.sum())
            # Undo regional scale factor applied using predicted speed, re-apply using true speed
            ps_f = res.speed_hat[fluid]
            ts_f = template.speed[fluid]
            q25, q75 = self.regional_q_edges_
            s_pred = np.where(ps_f <= q25, self.regional_scales_["wake_low_speed_q25"], np.where(ps_f >= q75, self.regional_scales_["freestream_high_q75"], self.regional_scales_["mid_shear_layer"]))
            tq25, tq75 = float(np.percentile(ts_f, 25)), float(np.percentile(ts_f, 75))
            s_true = np.where(ts_f <= tq25, self.regional_scales_["wake_low_speed_q25"], np.where(ts_f >= tq75, self.regional_scales_["freestream_high_q75"], self.regional_scales_["mid_shear_layer"]))
            ratio = s_true / np.maximum(s_pred, 1e-6)
            for arr in (res.sigma_u, res.sigma_v, res.sigma_w):
                arr[fluid] = arr[fluid] * ratio
        # Re-evaluate Factor C & D cleanly from scratch (no hidden coupling to regional_scales_)
        n_act = int(obs.usable_mask.sum())
        n_flagged = int(res.notes.get("n_flagged_faults", 0))
        fault_frac = (obs.network.n_sensors - (n_act - n_flagged)) / max(obs.network.n_sensors, 1)
        adaptive_mult = float(res.notes.get("uncertainty_multiplier", 1.0))

        # Start from pure coverage-based validity (without fault override)
        # Recompute base flag simply: if res was downgraded solely due to fault override we reconstruct it
        if n_flagged >= self.min_flagged_for_degraded or fault_frac > 0.2:
            if fault_frac >= 0.5 or (self.abstain_on_mult and adaptive_mult >= 2.2):
                res.validity_flag = ValidityFlag.ABSTAIN
            elif res.validity_flag == ValidityFlag.VALID:
                res.validity_flag = ValidityFlag.DEGRADED
        else:
            # Ensure we don't carry an unintended ABSTAIN from scalar regional_scales_ is None
            if (not self.abstain_on_mult) and res.validity_flag == ValidityFlag.ABSTAIN and fault_frac < 0.5:
                res.validity_flag = ValidityFlag.DEGRADED if res.n_sensors_used / max(obs.network.n_sensors, 1) < 0.85 else ValidityFlag.VALID
        return res


def compute_base_coverage_flag(template: FlowField, obs: SensorObservation, res) -> ValidityFlag:
    """Recompute pure geometric/sigma validity without fault-override logic."""
    usable_frac = res.n_sensors_used / max(obs.network.n_sensors, 1)
    fluid = template.fluid_mask
    vmap = res.validity_map
    valid_frac = float((vmap[fluid] == 2).sum()) / max(int(fluid.sum()), 1)
    if usable_frac < 0.4 or valid_frac < 0.10 or res.n_sensors_used < 3:
        return ValidityFlag.ABSTAIN
    if usable_frac < 0.85 or valid_frac < 0.45:
        return ValidityFlag.DEGRADED
    return ValidityFlag.VALID


def eval_validity_orthogonal(template: FlowField, obs: SensorObservation, res, min_flag: int, abstain_on_mult: bool) -> ValidityFlag:
    """Pure orthogonal Factor C + Factor D validity decision (zero hidden regional_scales_ check)."""
    base = compute_base_coverage_flag(template, obs, res)
    n_act = int(obs.usable_mask.sum())
    n_flagged = int(res.notes.get("n_flagged_faults", 0))
    n_clean = max(n_act - n_flagged, 0)
    fault_frac = (obs.network.n_sensors - n_clean) / max(obs.network.n_sensors, 1)
    adaptive_mult = float(res.notes.get("uncertainty_multiplier", 1.0))

    flag = base
    if fault_frac >= 0.5 or (abstain_on_mult and adaptive_mult >= 2.2):
        flag = ValidityFlag.ABSTAIN
    elif n_flagged >= min_flag or fault_frac > 0.2:
        if flag == ValidityFlag.VALID:
            flag = ValidityFlag.DEGRADED
    return flag


def main() -> None:
    t_start = time.perf_counter()
    geom = make_isolated_building(20.0, 10.0)
    loaded = load_cfd_directions(CFD_ROOT)
    n_dir = len(loaded)
    assert n_dir == 7, f"Expected 7 CFD directions, got {n_dir}"
    n_sensors = 16
    noise_std = 0.25
    n_cal_draws = 10

    print(f"Loaded {n_dir} CFD_RANS directions: {[d for d, _ in loaded]}")

    # ------------------------------------------------------------------
    # Pre-fit the 4 unique (A, B) model states per LODO fold (since C & D
    # act purely on validity decisions, guaranteeing exact identical seeds!)
    # ------------------------------------------------------------------
    lodo_by_ab: dict[tuple[int, int], list[dict]] = {(a, b): [] for a in (0, 1) for b in (0, 1)}
    per_dir_diag: list[dict] = []
    conf_mat = np.zeros((3, 3), dtype=np.float64)  # rows=true, cols=pred (0=wake,1=shear,2=free)
    oracle_wake_rows: list[dict] = []

    for test_idx in range(n_dir):
        test_deg, test_ff = loaded[test_idx]
        cal_idx = (test_idx + 1) % n_dir
        cal_deg, cal_ff = loaded[cal_idx]
        fit_fields = [ff for i, (_, ff) in enumerate(loaded) if i not in (test_idx, cal_idx)]
        assert_no_snapshot_leakage(fit_fields, [test_ff, cal_ff])
        assert_no_snapshot_leakage([cal_ff], [test_ff])

        net = place_sensors(test_ff, n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=42)
        obs_test = sample_virtual_sensors(test_ff, net, noise_std_mps=noise_std, seed=100 + test_idx)
        cal_f_rep = [cal_ff] * n_cal_draws
        cal_o_rep = [sample_virtual_sensors(cal_ff, net, noise_std_mps=noise_std, seed=300 + 10 * test_idx + k) for k in range(n_cal_draws)]
        n_modes = min(4, len(fit_fields) - 1)

        # Calibrate shared scalar, regional (pred), oracle regional (true), and innov_thresh
        m_cal = ControlledFAPOD(n_modes=n_modes, ridge=0.15, innov_thresh=3.2, min_flagged_for_degraded=1).fit(fit_fields)
        info_reg = m_cal.calibrate_regional_and_threshold(cal_f_rep, cal_o_rep, target_coverage=0.95, sensor_alpha=0.01)
        cal_thr = float(info_reg["innov_thresh"])
        raw_scalar = float(info_reg["raw_scalar_scale"])
        reg_scales_pred = {k: float(info_reg[k]) for k in ("wake_low_speed_q25", "mid_shear_layer", "freestream_high_q75")}
        q_edges_pred = m_cal.regional_q_edges_

        # Oracle true_spd regional scale calibration (diagnostic only!)
        m_ora = ControlledFAPOD(n_modes=n_modes, ridge=0.15, innov_thresh=cal_thr, oracle_regional=True).fit(fit_fields)
        reg_scales_ora = m_ora.calibrate_oracle_regional(cal_f_rep, cal_o_rep, target_coverage=0.95)

        for a in (0, 1):
            for b in (0, 1):
                thr_used = 3.2 if b == 0 else cal_thr
                mdl = ControlledFAPOD(n_modes=n_modes, ridge=0.15, innov_thresh=thr_used, min_flagged_for_degraded=1).fit(fit_fields)
                if a == 0:
                    mdl.raw_conformal_scale = raw_scalar
                    mdl.conformal_scale = max(0.05, raw_scalar)
                    mdl.regional_scales_ = None
                    mdl.regional_q_edges_ = None
                else:
                    mdl.raw_conformal_scale = raw_scalar
                    mdl.conformal_scale = max(0.05, raw_scalar)
                    mdl.regional_scales_ = dict(reg_scales_pred)
                    mdl.regional_q_edges_ = q_edges_pred

                res = mdl.reconstruct(test_ff, obs_test)
                rep = evaluate_reconstruction(test_ff, obs_test, res)
                rc = compute_region_coverage(test_ff, obs_test, res, nominal=0.95)
                lodo_by_ab[(a, b)].append(
                    {
                        "test_dir": test_deg,
                        "cal_dir": cal_deg,
                        "rmse": rep.rmse_speed,
                        "wake_rmse": rep.region_rmse["wake_low_speed_q25"],
                        "picp_95": rep.picp_95,
                        "mpiw_95": rep.mpiw_95,
                        "nll": rep.gaussian_nll,
                        "wake_cov95": rc["wake_low_speed_q25"],
                        "shear_cov95": rc["mid_shear_layer"],
                        "free_cov95": rc["freestream_high_q75"],
                        "adaptive_mult": float(res.notes.get("uncertainty_multiplier", 1.0)),
                        "n_flagged": int(res.notes.get("n_flagged_faults", 0)),
                        "thr_used": thr_used,
                        "raw_scalar": raw_scalar,
                        "reg_scales": reg_scales_pred if a == 1 else None,
                    }
                )

                # For (A=1, B=1), compute pred_spd vs true_spd confusion matrix + oracle comparison
                if a == 1 and b == 1:
                    fm = test_ff.fluid_mask
                    ts = test_ff.speed[fm]
                    ps = res.speed_hat[fm]
                    tq25, tq75 = np.percentile(ts, 25), np.percentile(ts, 75)
                    pq25, pq75 = q_edges_pred
                    tc = np.where(ts <= tq25, 0, np.where(ts >= tq75, 2, 1))
                    pc = np.where(ps <= pq25, 0, np.where(ps >= pq75, 2, 1))
                    for ti in range(3):
                        for pi in range(3):
                            conf_mat[ti, pi] += int(np.sum((tc == ti) & (pc == pi)))

                    # Oracle evaluation (diagnostic only!)
                    m_ora_eval = ControlledFAPOD(n_modes=n_modes, ridge=0.15, innov_thresh=cal_thr, oracle_regional=True).fit(fit_fields)
                    m_ora_eval.regional_scales_ = dict(reg_scales_ora)
                    m_ora_eval.regional_q_edges_ = q_edges_pred
                    res_ora = m_ora_eval.reconstruct_controlled(test_ff, obs_test)
                    rc_ora = compute_region_coverage(test_ff, obs_test, res_ora, nominal=0.95)
                    rep_ora = evaluate_reconstruction(test_ff, obs_test, res_ora)
                    oracle_wake_rows.append(
                        {
                            "test_dir": test_deg,
                            "pred_wake_cov": rc["wake_low_speed_q25"],
                            "oracle_wake_cov": rc_ora["wake_low_speed_q25"],
                            "pred_shear_cov": rc["mid_shear_layer"],
                            "oracle_shear_cov": rc_ora["mid_shear_layer"],
                            "pred_free_cov": rc["freestream_high_q75"],
                            "oracle_free_cov": rc_ora["freestream_high_q75"],
                            "pred_mpiw": rep.mpiw_95,
                            "oracle_mpiw": rep_ora.mpiw_95,
                        }
                    )
                    per_dir_diag.append(
                        {
                            "test_dir": test_deg,
                            "cal_dir": cal_deg,
                            "cal_thr": round(cal_thr, 3),
                            "raw_scalar": round(raw_scalar, 3),
                            "s_wake": round(reg_scales_pred["wake_low_speed_q25"], 3),
                            "s_shear": round(reg_scales_pred["mid_shear_layer"], 3),
                            "s_free": round(reg_scales_pred["freestream_high_q75"], 3),
                            "pred_q25_edge": round(float(pq25), 3),
                            "true_q25_edge": round(float(tq25), 3),
                        }
                    )

    # ------------------------------------------------------------------
    # 200-seed Fault-Free MC on held-out dir=45 deg (cal=60 deg) for all 16 cells
    # ------------------------------------------------------------------
    t_pos = next(i for i, (d, _) in enumerate(loaded) if d == 45)
    c_pos = (t_pos + 1) % n_dir
    mc_test_deg, mc_test = loaded[t_pos]
    mc_cal_deg, mc_cal = loaded[c_pos]
    mc_fit = [ff for i, (_, ff) in enumerate(loaded) if i not in (t_pos, c_pos)]
    assert_no_snapshot_leakage(mc_fit, [mc_test, mc_cal])
    n_modes_mc = min(4, len(mc_fit) - 1)

    net_cal = place_sensors(mc_cal, n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=0)
    cal_f_10 = [mc_cal] * n_cal_draws
    cal_o_10 = [sample_virtual_sensors(mc_cal, net_cal, noise_std_mps=noise_std, seed=900 + k) for k in range(n_cal_draws)]

    m_mc_cal = ControlledFAPOD(n_modes=n_modes_mc, ridge=0.15, innov_thresh=3.2).fit(mc_fit)
    mc_cal_info = m_mc_cal.calibrate_regional_and_threshold(cal_f_10, cal_o_10, target_coverage=0.95, sensor_alpha=0.01)
    mc_cal_thr = float(mc_cal_info["innov_thresh"])
    mc_raw_scalar = float(mc_cal_info["raw_scalar_scale"])
    mc_reg_scales = {k: float(mc_cal_info[k]) for k in ("wake_low_speed_q25", "mid_shear_layer", "freestream_high_q75")}
    mc_q_edges = m_mc_cal.regional_q_edges_

    # Also compute 1-draw calibration side-study on exact same cal sensor layout
    m_mc_1draw = ControlledFAPOD(n_modes=n_modes_mc, ridge=0.15, innov_thresh=3.2).fit(mc_fit)
    mc_1draw_info = m_mc_1draw.calibrate_regional_and_threshold([mc_cal], [cal_o_10[0]], target_coverage=0.95, sensor_alpha=0.01)

    mc_ab_raw: dict[tuple[int, int], list[dict]] = {(a, b): [] for a in (0, 1) for b in (0, 1)}
    mc_16_rows: list[dict] = []

    models_mc: dict[tuple[int, int], ControlledFAPOD] = {}
    for a in (0, 1):
        for b in (0, 1):
            mdl = ControlledFAPOD(n_modes=n_modes_mc, ridge=0.15, innov_thresh=(3.2 if b == 0 else mc_cal_thr)).fit(mc_fit)
            mdl.raw_conformal_scale = mc_raw_scalar
            mdl.conformal_scale = max(0.05, mc_raw_scalar)
            if a == 1:
                mdl.regional_scales_ = dict(mc_reg_scales)
                mdl.regional_q_edges_ = mc_q_edges
            else:
                mdl.regional_scales_ = None
                mdl.regional_q_edges_ = None
            models_mc[(a, b)] = mdl

    # Cache exact MC results per (a, b, seed) so C & D evaluate on identical draws
    mc_validity_cache: dict[tuple[int, int], list[tuple[FlowField, SensorObservation, object]]] = {(a, b): [] for a in (0, 1) for b in (0, 1)}
    for s in range(200):
        ns = place_sensors(mc_test, n_sensors=n_sensors, strategy="random", geometry=geom, seed=1000 + s)
        ob = sample_virtual_sensors(mc_test, ns, noise_std_mps=noise_std, seed=2000 + s)
        for a in (0, 1):
            for b in (0, 1):
                res = models_mc[(a, b)].reconstruct(mc_test, ob)
                rep = evaluate_reconstruction(mc_test, ob, res)
                rc = compute_region_coverage(mc_test, ob, res, nominal=0.95)
                mc_ab_raw[(a, b)].append(
                    {
                        "seed": s,
                        "rmse": rep.rmse_speed,
                        "wake_rmse": rep.region_rmse["wake_low_speed_q25"],
                        "picp_95": rep.picp_95,
                        "mpiw_95": rep.mpiw_95,
                        "wake_cov95": rc["wake_low_speed_q25"],
                        "shear_cov95": rc["mid_shear_layer"],
                        "free_cov95": rc["freestream_high_q75"],
                        "n_flagged": int(res.notes.get("n_flagged_faults", 0)),
                        "sensor_far": float(res.notes.get("n_flagged_faults", 0)) / n_sensors,
                        "adaptive_mult": float(res.notes.get("uncertainty_multiplier", 1.0)),
                    }
                )
                mc_validity_cache[(a, b)].append((mc_test, ob, res))

    # Build complete 2^4 = 16 table
    factorial_16: list[dict] = []
    for a, b, c, d in itertools.product((0, 1), repeat=4):
        min_flag = 1 if c == 0 else 2
        abstain_on = d == 0
        lodo_rows = lodo_by_ab[(a, b)]
        mc_rows = mc_ab_raw[(a, b)]
        flags = [eval_validity_orthogonal(tf, ob, res, min_flag=min_flag, abstain_on_mult=abstain_on) for (tf, ob, res) in mc_validity_cache[(a, b)]]
        deg_rate = float(np.mean([1.0 if fl != ValidityFlag.VALID else 0.0 for fl in flags]))
        abs_rate = float(np.mean([1.0 if fl == ValidityFlag.ABSTAIN else 0.0 for fl in flags]))
        factorial_16.append(
            {
                "config_id": f"A{a}B{b}C{c}D{d}",
                "A_scaling": "regional" if a else "scalar",
                "B_threshold": f"cal({mc_cal_thr:.2f})" if b else "fixed(3.20)",
                "C_min_flag": min_flag,
                "D_abstain_mult": "ON" if abstain_on else "OFF",
                "lodo_rmse_mean": round(float(np.mean([r["rmse"] for r in lodo_rows])), 4),
                "lodo_wake_rmse_mean": round(float(np.mean([r["wake_rmse"] for r in lodo_rows])), 4),
                "lodo_picp95_mean": round(float(np.mean([r["picp_95"] for r in lodo_rows])), 4),
                "lodo_wake_cov95_mean": round(float(np.mean([r["wake_cov95"] for r in lodo_rows])), 4),
                "lodo_shear_cov95_mean": round(float(np.mean([r["shear_cov95"] for r in lodo_rows])), 4),
                "lodo_free_cov95_mean": round(float(np.mean([r["free_cov95"] for r in lodo_rows])), 4),
                "lodo_mpiw95_mean": round(float(np.mean([r["mpiw_95"] for r in lodo_rows])), 4),
                "lodo_nll_mean": round(float(np.mean([r["nll"] for r in lodo_rows])), 4),
                "mc_rmse_mean": round(float(np.mean([r["rmse"] for r in mc_rows])), 4),
                "mc_picp95_mean": round(float(np.mean([r["picp_95"] for r in mc_rows])), 4),
                "mc_wake_cov95_mean": round(float(np.mean([r["wake_cov95"] for r in mc_rows])), 4),
                "mc_mpiw95_mean": round(float(np.mean([r["mpiw_95"] for r in mc_rows])), 4),
                "mc_sensor_far": round(float(np.mean([r["sensor_far"] for r in mc_rows])), 4),
                "mc_downgrade_rate": round(deg_rate, 4),
                "mc_abstain_rate": round(abs_rate, 4),
            }
        )

    # ------------------------------------------------------------------
    # Side-study 1: n_cal_draws = 1 vs 10 (identical cal seed 900)
    # ------------------------------------------------------------------
    cal_draw_study = {
        "n_cal_draws_1": {k: round(float(v), 4) for k, v in mc_1draw_info.items()},
        "n_cal_draws_10": {k: round(float(v), 4) for k, v in mc_cal_info.items()},
    }
    # Evaluate MC wake coverage & FAR with n_cal_draws=1
    for tag, info in (("n_cal_draws_1", mc_1draw_info), ("n_cal_draws_10", mc_cal_info)):
        for mode in ("scalar", "regional"):
            mdl = ControlledFAPOD(n_modes=n_modes_mc, ridge=0.15, innov_thresh=float(info["innov_thresh"])).fit(mc_fit)
            mdl.conformal_scale = max(0.05, float(info["raw_scalar_scale"]))
            if mode == "regional":
                mdl.regional_scales_ = {k: float(info[k]) for k in ("wake_low_speed_q25", "mid_shear_layer", "freestream_high_q75")}
                mdl.regional_q_edges_ = m_mc_1draw.regional_q_edges_ if tag == "n_cal_draws_1" else mc_q_edges
            else:
                mdl.regional_scales_ = None
            wcovs, pcovs, fars = [], [], []
            for s in range(200):
                ns = place_sensors(mc_test, n_sensors=n_sensors, strategy="random", geometry=geom, seed=1000 + s)
                ob = sample_virtual_sensors(mc_test, ns, noise_std_mps=noise_std, seed=2000 + s)
                res = mdl.reconstruct(mc_test, ob)
                rep = evaluate_reconstruction(mc_test, ob, res)
                rc = compute_region_coverage(mc_test, ob, res, nominal=0.95)
                wcovs.append(rc["wake_low_speed_q25"])
                pcovs.append(rep.picp_95)
                fars.append(float(res.notes.get("n_flagged_faults", 0)) / n_sensors)
            cal_draw_study[tag][f"{mode}_mc_picp95"] = round(float(np.mean(pcovs)), 4)
            cal_draw_study[tag][f"{mode}_mc_wake_cov95"] = round(float(np.mean(wcovs)), 4)
            cal_draw_study[tag][f"{mode}_mc_sensor_far"] = round(float(np.mean(fars)), 4)

    # ------------------------------------------------------------------
    # Side-study 2: Threshold Sensitivity Sweep (FAR / Downgrade / 7-Fault TPR / LODO RMSE)
    # ------------------------------------------------------------------
    thresholds = [2.0, 2.5, 3.2, 4.0, 5.0, 6.0, 8.0, 10.0, round(mc_cal_thr, 3), 14.0, 18.0]
    fault_specs = [
        ("dropout", 0.0),
        ("stuck_zero", 0.0),
        ("stuck_last_cal60", 0.0),
        ("stuck_last_pert4", 4.0),
        ("spike", 4.0),
        ("drift", 4.0),
        ("bias", 4.0),
        ("misplaced", 0.0),
    ]
    sweep_rows: list[dict] = []
    # Pre-fit LODO base models once per fold for speed
    lodo_base = []
    for test_idx in range(n_dir):
        test_deg, test_ff = loaded[test_idx]
        fit_fields = [ff for i, (_, ff) in enumerate(loaded) if i not in (test_idx, (test_idx + 1) % n_dir)]
        net = place_sensors(test_ff, n_sensors=n_sensors, strategy="rooftop_perimeter", geometry=geom, seed=42)
        obs_test = sample_virtual_sensors(test_ff, net, noise_std_mps=noise_std, seed=100 + test_idx)
        lodo_base.append((test_ff, obs_test, fit_fields, min(4, len(fit_fields) - 1)))

    for thr in thresholds:
        # LODO RMSE & wake RMSE vs tau_z
        l_rmses, l_wrmses = [], []
        for test_ff, obs_test, fit_fields, nm in lodo_base:
            mdl = ControlledFAPOD(n_modes=nm, ridge=0.15, innov_thresh=thr).fit(fit_fields)
            res = mdl.reconstruct(test_ff, obs_test)
            rep = evaluate_reconstruction(test_ff, obs_test, res)
            l_rmses.append(rep.rmse_speed)
            l_wrmses.append(rep.region_rmse["wake_low_speed_q25"])

        # Fault-free FAR & downgrade (100 seeds on dir=45 for fast clean curve)
        mdl_mc = ControlledFAPOD(n_modes=n_modes_mc, ridge=0.15, innov_thresh=thr).fit(mc_fit)
        mdl_mc.regional_scales_ = dict(mc_reg_scales)
        mdl_mc.regional_q_edges_ = mc_q_edges
        fars, deg_c0, deg_c1 = [], [], []
        for s in range(100):
            ns = place_sensors(mc_test, n_sensors=n_sensors, strategy="random", geometry=geom, seed=1000 + s)
            ob = sample_virtual_sensors(mc_test, ns, noise_std_mps=noise_std, seed=2000 + s)
            res = mdl_mc.reconstruct(mc_test, ob)
            nf = int(res.notes.get("n_flagged_faults", 0))
            fars.append(nf / n_sensors)
            deg_c0.append(1.0 if nf >= 1 else 0.0)
            deg_c1.append(1.0 if nf >= 2 else 0.0)

        # TPR per fault type (50 trials, 2 faulty sensors / 16)
        row = {
            "innov_thresh": thr,
            "lodo_rmse_mean": round(float(np.mean(l_rmses)), 4),
            "lodo_wake_rmse_mean": round(float(np.mean(l_wrmses)), 4),
            "sensor_far": round(float(np.mean(fars)), 4),
            "downgrade_min1": round(float(np.mean(deg_c0)), 4),
            "downgrade_min2": round(float(np.mean(deg_c1)), 4),
        }
        for ft_label, mag in fault_specs:
            tp = fn = 0
            for t in range(50):
                ns = place_sensors(mc_test, n_sensors=n_sensors, strategy="random", geometry=geom, seed=5000 + t)
                base = sample_virtual_sensors(mc_test, ns, noise_std_mps=noise_std, seed=6000 + t)
                if ft_label == "stuck_last_cal60":
                    stale = sample_virtual_sensors(mc_cal, ns, noise_std_mps=noise_std, seed=7000 + t).values
                    obf, subs = inject_typed_faults(base, fault_type="stuck_last", count=2, magnitude=0.0, seed=8000 + t, truth_field=mc_test, last_values=stale)
                elif ft_label == "stuck_last_pert4":
                    obf, subs = inject_typed_faults(base, fault_type="stuck_last", count=2, magnitude=mag, seed=8000 + t, truth_field=mc_test, last_values=None)
                else:
                    obf, subs = inject_typed_faults(base, fault_type=ft_label, count=2, magnitude=mag, seed=8000 + t, truth_field=mc_test)
                rf = mdl_mc.reconstruct(mc_test, obf)
                for st, dg in zip(subs, rf.notes["sensor_diagnostics"]):
                    if st != "none":
                        if dg["flagged"]:
                            tp += 1
                        else:
                            fn += 1
            row[f"tpr_{ft_label}"] = round(float(tp / max(tp + fn, 1)), 4)
        sweep_rows.append(row)

    # ------------------------------------------------------------------
    # Side-study 3: Simple temporal zero-variance guard on `stuck_last_cal60`
    # ------------------------------------------------------------------
    temp_tp = temp_fn = temp_fp = temp_tn = 0
    for t in range(50):
        ns = place_sensors(mc_test, n_sensors=n_sensors, strategy="random", geometry=geom, seed=5000 + t)
        base_prev = sample_virtual_sensors(mc_test, ns, noise_std_mps=noise_std, seed=6000 + t)
        base_curr = sample_virtual_sensors(mc_test, ns, noise_std_mps=noise_std, seed=9000 + t)
        # Inject stuck_last_cal60 where t and t-1 are IDENTICAL stale values
        stale = sample_virtual_sensors(mc_cal, ns, noise_std_mps=noise_std, seed=7000 + t).values
        obf_prev, _ = inject_typed_faults(base_prev, fault_type="stuck_last", count=2, magnitude=0.0, seed=8000 + t, last_values=stale)
        obf_curr, subs = inject_typed_faults(base_curr, fault_type="stuck_last", count=2, magnitude=0.0, seed=8000 + t, last_values=stale)
        du = np.linalg.norm(obf_curr.values - obf_prev.values, axis=1)
        for st, dv in zip(subs, du):
            flagged = bool(dv < 1e-6)
            if st != "none":
                if flagged: temp_tp += 1
                else: temp_fn += 1
            else:
                if flagged: temp_fp += 1
                else: temp_tn += 1
    temporal_guard = {
        "rule": "||u_t - u_{t-1}||_2 < 1e-6 m/s (exact stuck-sample check)",
        "stuck_last_cal60_tpr": round(temp_tp / max(temp_tp + temp_fn, 1), 4),
        "healthy_far": round(temp_fp / max(temp_fp + temp_tn, 1), 4),
        "note": "Requires consecutive-timestep sensor stream; not applicable to single-snapshot static tests.",
    }

    # Normalize confusion matrix by true-class row
    conf_norm = conf_mat / np.maximum(conf_mat.sum(axis=1, keepdims=True), 1.0)

    # Save raw CSV & JSON outputs
    with (OUT_DIR / "factorial_2x2x2x2.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(factorial_16[0].keys()))
        w.writeheader()
        w.writerows(factorial_16)

    with (OUT_DIR / "threshold_sweep.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(sweep_rows[0].keys()))
        w.writeheader()
        w.writerows(sweep_rows)

    with (OUT_DIR / "per_direction_diagnostics.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_dir_diag[0].keys()))
        w.writeheader()
        w.writerows(per_dir_diag)

    payload = {
        "data_source": "CFD_RANS",
        "baseline_tag": "v0.4.0 (commit 112faeb, read-only)",
        "runtime_s": round(time.perf_counter() - t_start, 2),
        "n_cal_draws_main": n_cal_draws,
        "mc_cal_info_10draw": {k: round(float(v), 4) for k, v in mc_cal_info.items()},
        "factorial_16": factorial_16,
        "calibration_draw_study": cal_draw_study,
        "region_confusion_matrix_counts": conf_mat.tolist(),
        "region_confusion_matrix_row_norm": np.round(conf_norm, 4).tolist(),
        "oracle_vs_predicted_regional_lodo": oracle_wake_rows,
        "per_direction_diagnostics": per_dir_diag,
        "threshold_sweep": sweep_rows,
        "temporal_guard_diagnostic": temporal_guard,
    }
    (OUT_DIR / "ablation_raw_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # ------------------------------------------------------------------
    # Generate crisp publication-style diagnostic figures
    # ------------------------------------------------------------------
    # Fig A: Threshold sensitivity (ROC / FAR vs TPR + LODO RMSE)
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), constrained_layout=True)
    fig.suptitle("PHI-FLOW v0.4.0 [CFD_RANS] — Innovation Threshold Sensitivity (Unconfounded)", fontweight="bold")
    thrs = [r["innov_thresh"] for r in sweep_rows]
    fars = [r["sensor_far"] for r in sweep_rows]
    axes[0].plot(thrs, fars, "o-", lw=2, color="#dc2626", label="Sensor FAR (fault-free)")
    axes[0].plot(thrs, [r["downgrade_min1"] for r in sweep_rows], "s--", lw=1.6, color="#ea580c", label="Sys downgrade (min=1)")
    axes[0].plot(thrs, [r["downgrade_min2"] for r in sweep_rows], "^--", lw=1.6, color="#0284c7", label="Sys downgrade (min=2)")
    axes[0].axvline(3.2, color="#64748b", ls=":", lw=1.2, label="v0.3 fixed (3.2)")
    axes[0].axvline(mc_cal_thr, color="#16a34a", ls=":", lw=1.2, label=f"v0.4 cal ({mc_cal_thr:.2f})")
    axes[0].set_xlabel(r"Innovation threshold $\tau_z$ ($\chi_3$ norm)")
    axes[0].set_ylabel("Rate")
    axes[0].set_title("False Alarms & Downgrades vs $\\tau_z$")
    axes[0].legend(fontsize=7.5); axes[0].grid(alpha=0.3); axes[0].set_ylim(-0.03, 1.05)

    for ft_label, lbl, col in (
        ("stuck_zero", "stuck_zero", "#0f172a"),
        ("spike", "spike (4 m/s)", "#0284c7"),
        ("drift", "drift (4 m/s)", "#0d9488"),
        ("bias", "bias (4 m/s)", "#7c3aed"),
        ("misplaced", "misplaced", "#d97706"),
        ("stuck_last_cal60", "stuck_last (cal=60°)", "#dc2626"),
        ("stuck_last_pert4", "stuck_last (pert 4 m/s)", "#ec4899"),
    ):
        axes[1].plot(thrs, [r[f"tpr_{ft_label}"] for r in sweep_rows], "o-", lw=1.7, ms=3.5, color=col, label=lbl)
    axes[1].axvline(3.2, color="#64748b", ls=":", lw=1.1)
    axes[1].axvline(mc_cal_thr, color="#16a34a", ls=":", lw=1.1)
    axes[1].set_xlabel(r"Innovation threshold $\tau_z$")
    axes[1].set_ylabel("Detection rate (TPR)")
    axes[1].set_title("7-Fault Sensitivity vs $\\tau_z$")
    axes[1].legend(fontsize=7.0, loc="lower left"); axes[1].grid(alpha=0.3); axes[1].set_ylim(-0.03, 1.05)

    axes[2].plot(thrs, [r["lodo_rmse_mean"] for r in sweep_rows], "o-", lw=2, color="#1d4ed8", label="Global LODO RMSE")
    axes[2].plot(thrs, [r["lodo_wake_rmse_mean"] for r in sweep_rows], "s--", lw=1.8, color="#0e7490", label="Wake q25 LODO RMSE")
    axes[2].axvline(3.2, color="#64748b", ls=":", lw=1.2)
    axes[2].axvline(mc_cal_thr, color="#16a34a", ls=":", lw=1.2)
    axes[2].set_xlabel(r"Innovation threshold $\tau_z$")
    axes[2].set_ylabel("RMSE (m/s)")
    axes[2].set_title("LODO Velocity Error vs $\\tau_z$")
    axes[2].legend(fontsize=8); axes[2].grid(alpha=0.3)
    fig.savefig(OUT_DIR / "fig_threshold_sensitivity.png", dpi=180)
    plt.close(fig)

    # Fig B: pred_spd vs true_spd confusion matrix + oracle wake coverage comparison
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.4), constrained_layout=True)
    fig.suptitle("PHI-FLOW v0.4.0 [CFD_RANS] — Predicted vs. True Region Partition Diagnostic", fontweight="bold")
    im = axes[0].imshow(conf_norm, cmap="Blues", vmin=0, vmax=1)
    labs = ["Wake q25", "Shear mid", "Free q75"]
    axes[0].set_xticks(range(3)); axes[0].set_xticklabels(labs)
    axes[0].set_yticks(range(3)); axes[0].set_yticklabels(labs)
    axes[0].set_xlabel("Predicted-speed class (deployable)")
    axes[0].set_ylabel("True-speed class (reference)")
    axes[0].set_title("Region Assignment Confusion (7 LODO dirs)")
    for i in range(3):
        for j in range(3):
            col = "white" if conf_norm[i, j] > 0.5 else "black"
            axes[0].text(j, i, f"{conf_norm[i,j]:.1%}", ha="center", va="center", color=col, fontweight="bold")
    fig.colorbar(im, ax=axes[0], shrink=0.82)

    dirs_lbl = [f"{r['test_dir']}°" for r in oracle_wake_rows]
    x = np.arange(len(dirs_lbl))
    axes[1].bar(x - 0.25, [r["wake_cov95"] for r in lodo_by_ab[(0, 1)]], 0.25, label="Scalar (A0,B1)", color="#94a3b8")
    axes[1].bar(x, [r["pred_wake_cov"] for r in oracle_wake_rows], 0.25, label="Regional pred (A1,B1)", color="#0284c7")
    axes[1].bar(x + 0.25, [r["oracle_wake_cov"] for r in oracle_wake_rows], 0.25, label="Regional oracle (diag)", color="#16a34a")
    axes[1].axhline(0.95, color="k", ls="--", lw=1.2, label="Nominal 95%")
    axes[1].set_xticks(x); axes[1].set_xticklabels(dirs_lbl)
    axes[1].set_ylabel("Empirical wake q25 coverage")
    axes[1].set_xlabel("Held-out wind direction")
    axes[1].set_title("Per-Direction Wake Coverage (Exchangeability Check)")
    axes[1].set_ylim(0.55, 1.03); axes[1].legend(fontsize=7.5); axes[1].grid(axis="y", alpha=0.3)
    fig.savefig(OUT_DIR / "fig_region_diagnostic.png", dpi=180)
    plt.close(fig)

    print(f"DONE in {payload['runtime_s']} s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
