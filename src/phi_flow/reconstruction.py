"""Transparent, uncertainty-aware 3D urban airflow reconstruction methods.

All reconstructors share one interface (`reconstruct(target_field_template, obs)`)
and return a `ReconstructionResult` with:
  - reconstructed velocity components (u_hat, v_hat, w_hat) with hard solid masking
  - spatial uncertainty estimates (sigma_u, sigma_v, sigma_w) >= 0
  - normalized continuity/divergence residual over interior fluid cells
  - wall penetration diagnostic (0.0 m/s inside buildings)
  - validity flag & per-voxel validity map (VALID=2, DEGRADED=1, ABSTAIN=0)
  - measured wall-clock reconstruction latency (ms)
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Sequence

import numpy as np

from phi_flow.contracts import (
    FlowField,
    ReconstructionResult,
    SensorObservation,
    ValidityFlag,
)


def compute_divergence_residual_norm(
    u: np.ndarray,
    v: np.ndarray,
    w: np.ndarray,
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
    fluid_mask: np.ndarray,
    u_ref: float,
) -> float:
    """Normalized L2 divergence residual (L / U_ref) * RMS(div u) on interior fluid cells."""
    if min(len(x), len(y), len(z)) < 3:
        return 0.0
    dx = np.gradient(x)
    dy = np.gradient(y)
    dz = np.gradient(z)
    du_dx = np.gradient(u, x, axis=0)
    dv_dy = np.gradient(v, y, axis=1)
    dw_dz = np.gradient(w, z, axis=2)
    div = du_dx + dv_dy + dw_dz

    # Restrict strictly to cells whose 6 face-neighbors are all fluid
    interior = fluid_mask.copy()
    interior[0, :, :] = False
    interior[-1, :, :] = False
    interior[:, 0, :] = False
    interior[:, -1, :] = False
    interior[:, :, 0] = False
    interior[:, :, -1] = False
    interior &= np.roll(fluid_mask, 1, axis=0) & np.roll(fluid_mask, -1, axis=0)
    interior &= np.roll(fluid_mask, 1, axis=1) & np.roll(fluid_mask, -1, axis=1)
    interior &= np.roll(fluid_mask, 1, axis=2) & np.roll(fluid_mask, -1, axis=2)
    if not np.any(interior):
        return 0.0

    char_len = float(np.cbrt((x[-1] - x[0]) * (y[-1] - y[0]) * (z[-1] - z[0])))
    scale = char_len / max(u_ref, 1e-6)
    rms_div = float(np.sqrt(np.mean(div[interior] ** 2)))
    _ = (dx, dy, dz)  # kept explicit for future cell-weighted norm
    return float(scale * rms_div)


def _compute_validity(
    fluid_mask: np.ndarray,
    grid_pts: np.ndarray,
    sensor_pts: np.ndarray,
    sigma_speed: np.ndarray,
    u_ref: float,
    n_usable: int,
    n_total: int,
    min_sensors: int = 3,
    valid_dist_m: float = 28.0,
    degraded_dist_m: float = 55.0,
) -> tuple[ValidityFlag, np.ndarray]:
    """Compute global and per-voxel validity maps from sensor coverage & uncertainty."""
    vmap = np.zeros(fluid_mask.shape, dtype=np.uint8)
    if n_usable < min_sensors or len(sensor_pts) == 0:
        return ValidityFlag.ABSTAIN, vmap

    from scipy.spatial import cKDTree  # noqa: PLC0415

    tree = cKDTree(sensor_pts)
    dists, _ = tree.query(grid_pts)
    dist_grid = dists.reshape(fluid_mask.shape)

    sig_ratio = sigma_speed / max(u_ref, 1e-6)
    valid_vox = fluid_mask & (dist_grid <= valid_dist_m) & (sig_ratio <= 0.35)
    degraded_vox = fluid_mask & (~valid_vox) & (dist_grid <= degraded_dist_m) & (sig_ratio <= 0.65)
    vmap[valid_vox] = 2
    vmap[degraded_vox] = 1

    usable_frac = n_usable / max(n_total, 1)
    valid_frac = float(valid_vox.sum()) / max(int(fluid_mask.sum()), 1)
    if usable_frac < 0.4 or valid_frac < 0.10:
        return ValidityFlag.ABSTAIN, vmap
    if usable_frac < 0.85 or valid_frac < 0.45:
        return ValidityFlag.DEGRADED, vmap
    return ValidityFlag.VALID, vmap


def _filter_active_sensors(
    obs: SensorObservation,
    robust_gating: bool = False,
    mad_thresh: float = 4.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Extract finite usable sensors; optionally reject extreme spike outliers via MAD."""
    usable = obs.usable_mask
    pts = obs.network.positions_enu[usable]
    vals = obs.values[usable]
    stds = obs.noise_std[usable]
    n_rejected = 0

    if robust_gating and len(vals) >= 6:
        speeds = np.linalg.norm(vals, axis=1)
        med = float(np.median(speeds))
        mad = float(np.median(np.abs(speeds - med)))
        scale = max(1.4826 * mad, 0.5)
        keep = np.abs(speeds - med) <= mad_thresh * scale
        if int(keep.sum()) >= 3:
            n_rejected = int((~keep).sum())
            pts = pts[keep]
            vals = vals[keep]
            stds = stds[keep]
    return pts, vals, stds, n_rejected


def _finalize_result(
    method_name: str,
    template: FlowField,
    obs: SensorObservation,
    u_hat: np.ndarray,
    v_hat: np.ndarray,
    w_hat: np.ndarray,
    sigma_u: np.ndarray,
    sigma_v: np.ndarray,
    sigma_w: np.ndarray,
    sensor_pts: np.ndarray,
    latency_ms: float,
    notes: dict | None = None,
) -> ReconstructionResult:
    solid = template.solid_mask
    fluid = template.fluid_mask
    u_hat = np.where(solid, 0.0, u_hat)
    v_hat = np.where(solid, 0.0, v_hat)
    w_hat = np.where(solid, 0.0, w_hat)
    sigma_u = np.where(solid, 0.0, np.maximum(sigma_u, 1e-3))
    sigma_v = np.where(solid, 0.0, np.maximum(sigma_v, 1e-3))
    sigma_w = np.where(solid, 0.0, np.maximum(sigma_w, 1e-3))

    wall_pen = float(np.sqrt(np.mean(u_hat[solid] ** 2 + v_hat[solid] ** 2 + w_hat[solid] ** 2))) if np.any(solid) else 0.0
    div_norm = compute_divergence_residual_norm(
        u_hat, v_hat, w_hat, template.x, template.y, template.z, fluid, template.reference_speed
    )
    sigma_speed = np.sqrt(sigma_u**2 + sigma_v**2 + sigma_w**2)
    flag, vmap = _compute_validity(
        fluid_mask=fluid,
        grid_pts=template.grid_points,
        sensor_pts=sensor_pts,
        sigma_speed=sigma_speed,
        u_ref=template.reference_speed,
        n_usable=len(sensor_pts),
        n_total=obs.network.n_sensors,
    )
    return ReconstructionResult(
        method_name=method_name,
        u_hat=u_hat,
        v_hat=v_hat,
        w_hat=w_hat,
        sigma_u=sigma_u,
        sigma_v=sigma_v,
        sigma_w=sigma_w,
        div_residual_norm=div_norm,
        wall_penetration_mps=wall_pen,
        validity_flag=flag,
        validity_map=vmap,
        latency_ms=latency_ms,
        n_sensors_used=len(sensor_pts),
        notes=notes or {},
    )


class BaseReconstructor(ABC):
    """Unified interface for all PHI-FLOW reconstruction baselines and models."""

    name: str = "base"

    @abstractmethod
    def reconstruct(
        self,
        template: FlowField,
        obs: SensorObservation,
        prev_values: np.ndarray | None = None,
    ) -> ReconstructionResult:
        """Estimate 3D velocity + uncertainty on template grid from sparse obs."""


class IDWReconstructor(BaseReconstructor):
    """Inverse-Distance Weighting (transparent baseline, Contract 4)."""

    def __init__(self, power: float = 2.0, eps_m: float = 2.0, robust_gating: bool = False) -> None:
        self.power = power
        self.eps_m = eps_m
        self.robust_gating = robust_gating
        self.name = "idw_robust" if robust_gating else "idw"

    def reconstruct(
        self,
        template: FlowField,
        obs: SensorObservation,
        prev_values: np.ndarray | None = None,
    ) -> ReconstructionResult:
        t0 = time.perf_counter()
        pts, vals, stds, n_rej = _filter_active_sensors(obs, robust_gating=self.robust_gating)
        shape = template.shape
        if len(pts) == 0:
            zeros = np.zeros(shape, dtype=np.float64)
            big = np.full(shape, template.reference_speed, dtype=np.float64)
            return _finalize_result(self.name, template, obs, zeros, zeros, zeros, big, big, big, pts, (time.perf_counter() - t0) * 1e3)

        grid_pts = template.grid_points
        diff = grid_pts[:, None, :] - pts[None, :, :]
        dist = np.linalg.norm(diff, axis=-1)
        weights = 1.0 / (dist + self.eps_m) ** self.power
        w_sum = np.sum(weights, axis=1, keepdims=True)
        w_norm = weights / np.maximum(w_sum, 1e-12)

        pred = w_norm @ vals  # (M, 3)
        # Distance-inflated weighted spread as a transparent uncertainty proxy
        min_dist = np.min(dist, axis=1, keepdims=True)
        obs_var = np.mean(stds**2, axis=0, keepdims=True) if stds.size else 0.04
        weighted_var = np.sum(w_norm[:, :, None] * (vals[None, :, :] - pred[:, None, :]) ** 2, axis=1)
        # Scale spread smoothly with distance from closest active probe
        dist_factor = np.clip(min_dist / 25.0, 0.25, 1.5)
        sig = np.sqrt(np.maximum(weighted_var * 0.55 + obs_var, 1e-4)) * dist_factor

        latency_ms = (time.perf_counter() - t0) * 1e3
        return _finalize_result(
            self.name,
            template,
            obs,
            pred[:, 0].reshape(shape),
            pred[:, 1].reshape(shape),
            pred[:, 2].reshape(shape),
            sig[:, 0].reshape(shape),
            sig[:, 1].reshape(shape),
            sig[:, 2].reshape(shape),
            pts,
            latency_ms,
            notes={"power": self.power, "eps_m": self.eps_m, "n_rejected_outliers": n_rej},
        )


class RBFReconstructor(BaseReconstructor):
    """Regularized Radial Basis Function interpolator with distance-aware uncertainty."""

    def __init__(self, kernel: str = "thin_plate_spline", smoothing: float = 0.5, robust_gating: bool = False) -> None:
        self.kernel = kernel
        self.smoothing = smoothing
        self.robust_gating = robust_gating
        self.name = "rbf_robust" if robust_gating else "rbf"

    def reconstruct(
        self,
        template: FlowField,
        obs: SensorObservation,
        prev_values: np.ndarray | None = None,
    ) -> ReconstructionResult:
        t0 = time.perf_counter()
        pts, vals, stds, n_rej = _filter_active_sensors(obs, robust_gating=self.robust_gating)
        shape = template.shape
        if len(pts) < 4:
            fallback = IDWReconstructor(robust_gating=self.robust_gating).reconstruct(template, obs)
            fallback.method_name = self.name
            fallback.notes["fallback"] = "idw_insufficient_points"
            return fallback

        from scipy.interpolate import RBFInterpolator  # noqa: PLC0415
        from scipy.spatial import cKDTree  # noqa: PLC0415

        try:
            rbf = RBFInterpolator(pts, vals, kernel=self.kernel, smoothing=self.smoothing)
            grid_pts = template.grid_points
            pred = rbf(grid_pts)
        except np.linalg.LinAlgError:
            # Degenerate/sparse sensor layout (e.g. coplanar rooftop points at N=4)
            # makes the thin-plate-spline system singular: degrade gracefully to IDW
            # instead of crashing the pipeline.
            fallback = IDWReconstructor(power=2.0, eps_m=2.0, robust_gating=self.robust_gating).reconstruct(
                template, obs
            )
            fallback.method_name = self.name
            fallback.notes["fallback"] = "rbf_singular_matrix"
            return fallback
        # Clip extreme polynomial extrapolation spikes outside domain
        v_cap = 2.5 * max(template.reference_speed, 1.0)
        pred = np.clip(pred, -v_cap, v_cap)

        # Residual + distance-to-nearest-sensor heuristic uncertainty
        resid_std = np.std(rbf(pts) - vals, axis=0, keepdims=True)
        obs_std = np.mean(stds, axis=0, keepdims=True) if stds.size else 0.1
        base_sig = np.maximum(np.hypot(resid_std, obs_std), 0.15)
        tree = cKDTree(pts)
        min_dist, _ = tree.query(grid_pts)
        field_scale = np.std(vals, axis=0, keepdims=True)
        sig = base_sig + 0.5 * field_scale * (1.0 - np.exp(-min_dist[:, None] / 28.0))

        latency_ms = (time.perf_counter() - t0) * 1e3
        return _finalize_result(
            self.name,
            template,
            obs,
            pred[:, 0].reshape(shape),
            pred[:, 1].reshape(shape),
            pred[:, 2].reshape(shape),
            sig[:, 0].reshape(shape),
            sig[:, 1].reshape(shape),
            sig[:, 2].reshape(shape),
            pts,
            latency_ms,
            notes={"kernel": self.kernel, "smoothing": self.smoothing, "n_rejected_outliers": n_rej},
        )


class GPReconstructor(BaseReconstructor):
    """Gaussian Process Regressor providing exact Bayesian posterior predictive std dev."""

    def __init__(self, length_scale_init: float = 25.0, robust_gating: bool = False, seed: int = 0) -> None:
        self.length_scale_init = length_scale_init
        self.robust_gating = robust_gating
        self.seed = seed
        self.name = "gp_robust" if robust_gating else "gp"

    def reconstruct(
        self,
        template: FlowField,
        obs: SensorObservation,
        prev_values: np.ndarray | None = None,
    ) -> ReconstructionResult:
        t0 = time.perf_counter()
        pts, vals, stds, n_rej = _filter_active_sensors(obs, robust_gating=self.robust_gating)
        shape = template.shape
        if len(pts) < 3:
            zeros = np.zeros(shape, dtype=np.float64)
            big = np.full(shape, template.reference_speed, dtype=np.float64)
            return _finalize_result(self.name, template, obs, zeros, zeros, zeros, big, big, big, pts, (time.perf_counter() - t0) * 1e3)

        grid_pts = template.grid_points
        fluid_flat = template.fluid_mask.ravel()
        query_pts = grid_pts[fluid_flat]

        preds_full = np.zeros((grid_pts.shape[0], 3), dtype=np.float64)
        sigs_full = np.zeros((grid_pts.shape[0], 3), dtype=np.float64)
        ls_fitted: list[float] = []
        noise_init = max(float(np.mean(stds**2)) if stds.size else 0.04, 1e-3)

        from sklearn.gaussian_process import GaussianProcessRegressor  # noqa: PLC0415
        from sklearn.gaussian_process.kernels import ConstantKernel, RBF, WhiteKernel  # noqa: PLC0415

        for comp in range(3):
            y = vals[:, comp]
            y_mean = float(np.mean(y))
            var_init = max(float(np.var(y)), 0.1)
            kernel = ConstantKernel(var_init, (1e-2, 1e3)) * RBF(
                length_scale=self.length_scale_init, length_scale_bounds=(4.0, 200.0)
            ) + WhiteKernel(noise_level=noise_init, noise_level_bounds=(1e-4, 25.0))
            gpr = GaussianProcessRegressor(
                kernel=kernel,
                n_restarts_optimizer=1,
                random_state=self.seed + comp,
                normalize_y=False,
            )
            gpr.fit(pts, y - y_mean)
            mu, sd = gpr.predict(query_pts, return_std=True)
            preds_full[fluid_flat, comp] = mu + y_mean
            sigs_full[fluid_flat, comp] = sd
            ls_fitted.append(float(gpr.kernel_.k1.k2.length_scale))

        latency_ms = (time.perf_counter() - t0) * 1e3
        return _finalize_result(
            self.name,
            template,
            obs,
            preds_full[:, 0].reshape(shape),
            preds_full[:, 1].reshape(shape),
            preds_full[:, 2].reshape(shape),
            sigs_full[:, 0].reshape(shape),
            sigs_full[:, 1].reshape(shape),
            sigs_full[:, 2].reshape(shape),
            pts,
            latency_ms,
            notes={"fitted_length_scales_m": ls_fitted, "n_rejected_outliers": n_rej},
        )


class GappyPODReconstructor(BaseReconstructor):
    """Regularized Gappy POD (Everson & Sirovich) with analytical Bayesian UQ.

    Trained strictly on an offline snapshot library (`fit()`), keeping the held-out
    test case completely unseen. Adds truncation variance from discarded POD modes
    so uncertainty remains honest even when sensor count is high.
    """

    def __init__(self, n_modes: int = 8, ridge: float = 0.15, robust_gating: bool = False) -> None:
        self.n_modes = n_modes
        self.ridge = ridge
        self.robust_gating = robust_gating
        self.name = "gappy_pod_robust" if robust_gating else "gappy_pod"
        self.mean_vec_: np.ndarray | None = None
        self.modes_: np.ndarray | None = None  # (3*n_fluid, r)
        self.singular_values_: np.ndarray | None = None
        self.trunc_var_: np.ndarray | None = None  # (3*n_fluid,)
        self.fluid_mask_: np.ndarray | None = None
        self.n_fluid_: int = 0
        self._fluid_xyz: np.ndarray | None = None

    def fit(self, snapshots: Sequence[FlowField]) -> "GappyPODReconstructor":
        if len(snapshots) < 2:
            raise ValueError("GappyPODReconstructor requires at least 2 training snapshots.")
        ref = snapshots[0]
        fluid = ref.fluid_mask
        self.fluid_mask_ = fluid
        self.n_fluid_ = int(fluid.sum())
        grid_pts = ref.grid_points
        self._fluid_xyz = grid_pts[fluid.ravel()]

        cols = []
        for s in snapshots:
            if s.shape != ref.shape or not np.array_equal(s.fluid_mask, fluid):
                raise ValueError("All POD training snapshots must share identical grid and geometry.")
            vec = np.concatenate([s.u[fluid], s.v[fluid], s.w[fluid]])
            cols.append(vec)
        mat = np.column_stack(cols)  # (3*n_fluid, M)
        self.mean_vec_ = np.mean(mat, axis=1)
        centered = mat - self.mean_vec_[:, None]

        u_mat, s_vals, _ = np.linalg.svd(centered, full_matrices=False)
        r = min(self.n_modes, u_mat.shape[1])
        self.modes_ = u_mat[:, :r]
        self.singular_values_ = s_vals[:r]

        # Estimate per-DOF residual variance from truncated modes + small baseline floor
        recon = self.modes_ @ (self.modes_.T @ centered)
        resid = centered - recon
        self.trunc_var_ = np.mean(resid**2, axis=1) + 1e-3
        return self

    def reconstruct(
        self,
        template: FlowField,
        obs: SensorObservation,
        prev_values: np.ndarray | None = None,
    ) -> ReconstructionResult:
        if self.modes_ is None or self.mean_vec_ is None or self._fluid_xyz is None or self.trunc_var_ is None:
            raise RuntimeError("GappyPODReconstructor must be fit() on training snapshots before reconstruct().")
        t0 = time.perf_counter()
        pts, vals, stds, n_rej = _filter_active_sensors(obs, robust_gating=self.robust_gating)
        shape = template.shape
        fluid = template.fluid_mask
        n_f = self.n_fluid_

        if len(pts) == 0:
            rec_vec = self.mean_vec_
            var_vec = self.trunc_var_ + np.sum(
                (self.modes_ * (self.singular_values_ / np.sqrt(max(len(self.singular_values_), 1)))) ** 2, axis=1
            )
        else:
            from scipy.spatial import cKDTree  # noqa: PLC0415

            tree = cKDTree(self._fluid_xyz)
            _, idx = tree.query(pts)
            row_idx = np.concatenate([idx, idx + n_f, idx + 2 * n_f])
            y_vec = np.concatenate([vals[:, 0], vals[:, 1], vals[:, 2]])
            m_mat = self.modes_[row_idx, :]  # (3*K, r)
            rhs = y_vec - self.mean_vec_[row_idx]

            # Regularized Bayesian ridge solve using empirical modal prior variance
            s_var = (self.singular_values_**2) / max(len(self.singular_values_), 1)
            obs_var = max(float(np.mean(stds**2)) if stds.size else 0.09, 1e-3)
            prior_prec = self.ridge * (obs_var / np.maximum(s_var, 1e-4))
            gram = m_mat.T @ m_mat + np.diag(prior_prec)
            cov_a = obs_var * np.linalg.inv(gram)
            a_hat = np.linalg.solve(gram, m_mat.T @ rhs)

            rec_vec = self.mean_vec_ + self.modes_ @ a_hat
            # Epistemic modal variance + truncated-mode variance
            epistemic_var = np.sum((self.modes_ @ cov_a) * self.modes_, axis=1)
            var_vec = np.maximum(epistemic_var + self.trunc_var_, 1e-4)

        u_hat = np.zeros(shape, dtype=np.float64)
        v_hat = np.zeros(shape, dtype=np.float64)
        w_hat = np.zeros(shape, dtype=np.float64)
        su = np.zeros(shape, dtype=np.float64)
        sv = np.zeros(shape, dtype=np.float64)
        sw = np.zeros(shape, dtype=np.float64)
        u_hat[fluid], v_hat[fluid], w_hat[fluid] = rec_vec[:n_f], rec_vec[n_f : 2 * n_f], rec_vec[2 * n_f :]
        sd = np.sqrt(var_vec)
        su[fluid], sv[fluid], sw[fluid] = sd[:n_f], sd[n_f : 2 * n_f], sd[2 * n_f :]

        latency_ms = (time.perf_counter() - t0) * 1e3
        return _finalize_result(
            self.name,
            template,
            obs,
            u_hat,
            v_hat,
            w_hat,
            su,
            sv,
            sw,
            pts,
            latency_ms,
            notes={
                "n_modes": int(self.modes_.shape[1]),
                "ridge": self.ridge,
                "n_rejected_outliers": n_rej,
            },
        )


class FaultAwareGappyPODReconstructor(GappyPODReconstructor):
    """Fault-aware Gappy POD with Huber-IRLS + modal innovation gating + conformal UQ.

    Specifically addresses the failure mode exposed in PHI-FLOW Foundation Benchmark
    v0.1.0, where speed-only MAD gating missed stuck-at-zero sensors inside/near the
    building wake and left Gappy POD overconfident (`PICP@95 = 0.39`, `VALID`).

    Algorithm:
      1. Iteratively Reweighted Least Squares (Huber-IRLS) using the POD spatial prior
         to resist both spike outliers and spatially inconsistent stuck-at-zero sensors.
      2. Per-sensor modal innovation z-score check: flags sensors contradicting the
         physics-informed POD consensus even if their raw speed looks plausible globally.
      3. Refit Bayesian ridge POD strictly on the consistent sensor subset.
      4. Innovation-adaptive + optional split-conformal uncertainty scaling so coverage
         stays calibrated and `validity_flag` downgrades to `DEGRADED`/`ABSTAIN` cleanly.
    """

    def __init__(
        self,
        n_modes: int = 8,
        ridge: float = 0.15,
        innov_thresh: float = 3.2,
        irls_iters: int = 10,
        huber_delta: float = 1.5,
        conformal_scale: float = 1.0,
        min_flagged_for_degraded: int = 2,
        abstain_on_mult: bool = False,
        abstain_innov_ratio_thresh: float = 2.2,
        temporal_stuck_tol: float | None = None,
    ) -> None:
        super().__init__(n_modes=n_modes, ridge=ridge, robust_gating=False)
        self.name = "gappy_pod_fault_aware"
        self.innov_thresh = innov_thresh
        self.irls_iters = irls_iters
        self.huber_delta = huber_delta
        self.conformal_scale = conformal_scale
        self.raw_conformal_scale: float = conformal_scale
        self.min_flagged_for_degraded = min_flagged_for_degraded
        # Factor D disabled by default: comparing conformal-scaled adaptive_mult
        # against 2.2 caused 100% false ABSTAIN on fault-free out-of-angle CFD runs.
        # When explicitly enabled, compare unscaled `innov_ratio` instead.
        self.abstain_on_mult = abstain_on_mult
        self.abstain_innov_ratio_thresh = abstain_innov_ratio_thresh
        # Optional diagnostic temporal zero-variance guard (set from sensor resolution,
        # NOT test data, e.g. 1e-6 m/s for exact frozen samples).
        self.temporal_stuck_tol = temporal_stuck_tol
        self.regional_scales_: dict[str, float] | None = None
        self.regional_q_edges_: tuple[float, float] | None = None
        self.calibrated_innov_thresh_: float | None = None

    def calibrate_conformal(
        self,
        cal_fields: Sequence[FlowField],
        cal_obs: Sequence[SensorObservation],
        target_coverage: float = 0.95,
    ) -> float:
        """Compute a finite-sample split-conformal multiplier for component-wise sigma.

        No artificial max(1.0, ...) floor is applied: the raw empirical quantile
        is stored in ``raw_conformal_scale`` and used directly (clamped only above
        0.05 to avoid degenerate zero variance). Coverage is marginal and NOT
        guaranteed under distribution shift (unseen geometries or fault regimes).
        """
        if len(cal_fields) != len(cal_obs) or len(cal_fields) == 0:
            raise ValueError("cal_fields and cal_obs must be non-empty and equal length.")
        z_nom = 1.9600 if target_coverage >= 0.94 else 1.6449
        scores: list[np.ndarray] = []
        self.conformal_scale = 1.0
        for fld, ob in zip(cal_fields, cal_obs):
            res = self.reconstruct(fld, ob)
            mask = fld.fluid_mask
            e = np.concatenate(
                [
                    np.abs(res.u_hat[mask] - fld.u[mask]),
                    np.abs(res.v_hat[mask] - fld.v[mask]),
                    np.abs(res.w_hat[mask] - fld.w[mask]),
                ]
            )
            s = np.maximum(
                np.concatenate([res.sigma_u[mask], res.sigma_v[mask], res.sigma_w[mask]]),
                1e-4,
            )
            scores.append(e / (z_nom * s))
        all_scores = np.concatenate(scores)
        n = len(all_scores)
        q_level = min(1.0, np.ceil((n + 1) * target_coverage) / n)
        raw_scale = float(np.quantile(all_scores, q_level))
        self.raw_conformal_scale = raw_scale
        self.conformal_scale = float(max(0.05, raw_scale))
        self.regional_scales_ = None
        self.regional_q_edges_ = None
        return self.raw_conformal_scale

    def calibrate_regional_and_threshold(
        self,
        cal_fields: Sequence[FlowField],
        cal_obs: Sequence[SensorObservation],
        target_coverage: float = 0.95,
        sensor_alpha: float = 0.01,
    ) -> dict[str, float]:
        """Calibrate region-conditional conformal scales AND innovation threshold.

        Splits calibration fluid voxels by **predicted** speed quantiles (q25, q75)
        so inference requires NO access to test ground truth. Also calibrates
        ``innov_thresh`` from fault-free calibration sensor innovations to reduce
        unnecessary false alarms without tuning on test data.
        """
        if len(cal_fields) != len(cal_obs) or len(cal_fields) == 0:
            raise ValueError("cal_fields and cal_obs must be non-empty and equal length.")
        z_nom = 1.9600 if target_coverage >= 0.94 else 1.6449

        prev_reg = self.regional_scales_
        prev_scale = self.conformal_scale
        prev_thr = self.innov_thresh
        self.regional_scales_ = None
        self.conformal_scale = 1.0
        # Use a wide initial gate during calibration so we measure raw fault-free z-scores
        self.innov_thresh = 1e6

        all_pred_spd: list[np.ndarray] = []
        all_err_comp: list[np.ndarray] = []
        all_sig_comp: list[np.ndarray] = []
        all_z_sensors: list[np.ndarray] = []

        for fld, ob in zip(cal_fields, cal_obs):
            res = self.reconstruct(fld, ob)
            mask = fld.fluid_mask
            ps = res.speed_hat[mask]
            # Repeat predicted speed 3x to align with (u, v, w) component errors
            all_pred_spd.append(np.concatenate([ps, ps, ps]))
            all_err_comp.append(
                np.concatenate(
                    [
                        np.abs(res.u_hat[mask] - fld.u[mask]),
                        np.abs(res.v_hat[mask] - fld.v[mask]),
                        np.abs(res.w_hat[mask] - fld.w[mask]),
                    ]
                )
            )
            all_sig_comp.append(
                np.maximum(
                    np.concatenate([res.sigma_u[mask], res.sigma_v[mask], res.sigma_w[mask]]),
                    1e-4,
                )
            )
            for dg in res.notes.get("sensor_diagnostics", []):
                if dg.get("innov_z") is not None:
                    all_z_sensors.append(np.array([float(dg["innov_z"])]))

        p_spd = np.concatenate(all_pred_spd)
        err = np.concatenate(all_err_comp)
        sig = np.concatenate(all_sig_comp)
        q25, q75 = float(np.percentile(p_spd, 25)), float(np.percentile(p_spd, 75))
        self.regional_q_edges_ = (q25, q75)

        masks = {
            "wake_low_speed_q25": p_spd <= q25,
            "mid_shear_layer": (p_spd > q25) & (p_spd < q75),
            "freestream_high_q75": p_spd >= q75,
        }
        reg_scales: dict[str, float] = {}
        for rname, rm in masks.items():
            scores = err[rm] / (z_nom * sig[rm])
            n = len(scores)
            q_lvl = min(1.0, np.ceil((n + 1) * target_coverage) / max(n, 1))
            reg_scales[rname] = float(max(0.05, np.quantile(scores, q_lvl)))

        # Also store scalar fallback scale for reporting
        all_sc = err / (z_nom * sig)
        q_all = min(1.0, np.ceil((len(all_sc) + 1) * target_coverage) / len(all_sc))
        raw_scalar = float(np.quantile(all_sc, q_all))
        self.raw_conformal_scale = raw_scalar
        self.conformal_scale = float(max(0.05, raw_scalar))
        self.regional_scales_ = reg_scales

        if all_z_sensors:
            z_arr = np.concatenate(all_z_sensors)
            q_z = float(np.quantile(z_arr, min(1.0, 1.0 - sensor_alpha)))
            # Multiply slightly for finite-sample conservatism across unseen wind angles
            self.innov_thresh = float(np.clip(1.10 * q_z, max(prev_thr, 3.2), 14.0))
            self.calibrated_innov_thresh_ = self.innov_thresh
        else:
            self.innov_thresh = prev_thr
        _ = (prev_reg, prev_scale)
        return {
            **reg_scales,
            "raw_scalar_scale": raw_scalar,
            "innov_thresh": self.innov_thresh,
        }

    def reconstruct(
        self,
        template: FlowField,
        obs: SensorObservation,
        prev_values: np.ndarray | None = None,
    ) -> ReconstructionResult:
        if self.modes_ is None or self.mean_vec_ is None or self._fluid_xyz is None or self.trunc_var_ is None:
            raise RuntimeError("FaultAwareGappyPODReconstructor must be fit() before reconstruct().")

        t0 = time.perf_counter()
        pts, vals, stds, _ = _filter_active_sensors(obs, robust_gating=False)
        shape = template.shape
        fluid = template.fluid_mask
        n_f = self.n_fluid_
        r = self.modes_.shape[1]

        if len(pts) == 0:
            return super().reconstruct(template, obs)

        from scipy.spatial import cKDTree  # noqa: PLC0415

        tree = cKDTree(self._fluid_xyz)
        _, idx = tree.query(pts)
        n_act = len(pts)
        row_u, row_v, row_w = idx, idx + n_f, idx + 2 * n_f
        row_idx = np.concatenate([row_u, row_v, row_w])
        m_mat = self.modes_[row_idx, :]  # (3*n_act, r)
        y_vec = np.concatenate([vals[:, 0], vals[:, 1], vals[:, 2]])
        rhs = y_vec - self.mean_vec_[row_idx]

        s_var = (self.singular_values_**2) / max(len(self.singular_values_), 1)
        obs_var = max(float(np.mean(stds**2)) if stds.size else 0.09, 1e-3)
        obs_std = np.sqrt(obs_var)
        trunc_sensor = np.maximum(self.trunc_var_[row_idx], 1e-4)
        expected_std = np.sqrt(obs_var + trunc_sensor)
        prior_prec = np.diag(self.ridge * (obs_var / np.maximum(s_var, 1e-4)))

        # Step 1: Huber-IRLS modal fit (resistant to both spikes & stuck-at-zero sensors)
        w_sensor = np.ones(n_act, dtype=np.float64)
        a_hat = np.zeros(r, dtype=np.float64)
        for _ in range(self.irls_iters):
            w_vec = np.tile(w_sensor, 3)
            wm = m_mat * w_vec[:, None]
            gram = wm.T @ m_mat + prior_prec
            a_hat = np.linalg.solve(gram, wm.T @ rhs)
            resid_vec = rhs - m_mat @ a_hat
            resid_mat = resid_vec.reshape(3, n_act).T  # (n_act, 3)
            # Sensor-level normalized innovation (vector magnitude / expected scale)
            scale_mat = expected_std.reshape(3, n_act).T
            norm_innov = np.sqrt(np.sum((resid_mat / scale_mat) ** 2, axis=1))
            delta = self.huber_delta * np.sqrt(3.0)
            w_sensor = np.where(norm_innov <= delta, 1.0, delta / np.maximum(norm_innov, 1e-6))

        # Step 2: Innovation-residual consistency gating (per sensor)
        resid_vec = rhs - m_mat @ a_hat
        resid_mat = resid_vec.reshape(3, n_act).T
        scale_mat = expected_std.reshape(3, n_act).T
        sensor_z = np.sqrt(np.sum((resid_mat / scale_mat) ** 2, axis=1))
        # Ensure we use leave-in innovation relative to robust noise floor
        clean_mask = sensor_z <= self.innov_thresh
        # Optional diagnostic temporal zero-variance check (frozen-sample stuck_last)
        temp_stuck_mask = np.zeros(n_act, dtype=bool)
        if self.temporal_stuck_tol is not None and prev_values is not None:
            usable_pv = prev_values[obs.usable_mask]
            if usable_pv.shape == vals.shape:
                du = np.linalg.norm(vals - usable_pv, axis=1)
                temp_stuck_mask = np.isfinite(du) & (du < self.temporal_stuck_tol)
                clean_mask = clean_mask & (~temp_stuck_mask)
        min_keep = min(n_act, max(3, min(r, n_act)))
        if int(clean_mask.sum()) < min_keep:
            # Keep the lowest-innovation sensors if too many were flagged
            order = np.argsort(sensor_z)
            clean_mask = np.zeros(n_act, dtype=bool)
            clean_mask[order[:min_keep]] = True

        flagged_ids = [
            obs.network.sensor_ids[int(orig_i)]
            for orig_i, ok in zip(np.flatnonzero(obs.usable_mask), clean_mask)
            if not ok
        ]
        n_flagged = len(flagged_ids)

        # Step 3: Refit Bayesian ridge Gappy POD strictly on consistent sensor subset
        clean_pts = pts[clean_mask]
        clean_idx = idx[clean_mask]
        c_rows = np.concatenate([clean_idx, clean_idx + n_f, clean_idx + 2 * n_f])
        c_y = np.concatenate([vals[clean_mask, 0], vals[clean_mask, 1], vals[clean_mask, 2]])
        c_m = self.modes_[c_rows, :]
        c_rhs = c_y - self.mean_vec_[c_rows]
        gram_c = c_m.T @ c_m + prior_prec
        cov_a = obs_var * np.linalg.inv(gram_c)
        a_final = np.linalg.solve(gram_c, c_m.T @ c_rhs)

        rec_vec = self.mean_vec_ + self.modes_ @ a_final
        epistemic_var = np.sum((self.modes_ @ cov_a) * self.modes_, axis=1)

        # Step 4: Innovation-adaptive + (optional) region-conditional conformal uncertainty
        clean_z = sensor_z[clean_mask]
        innov_ratio = float(np.median(clean_z) / 1.538) if clean_z.size else 1.0
        fault_frac = (obs.network.n_sensors - int(clean_mask.sum())) / max(obs.network.n_sensors, 1)
        base_var_fluid = np.maximum(epistemic_var + self.trunc_var_, 1e-4)

        u_hat = np.zeros(shape, dtype=np.float64)
        v_hat = np.zeros(shape, dtype=np.float64)
        w_hat = np.zeros(shape, dtype=np.float64)
        u_hat[fluid], v_hat[fluid], w_hat[fluid] = rec_vec[:n_f], rec_vec[n_f : 2 * n_f], rec_vec[2 * n_f :]

        if self.regional_scales_ is not None and self.regional_q_edges_ is not None:
            pred_spd_f = np.sqrt(rec_vec[:n_f] ** 2 + rec_vec[n_f : 2 * n_f] ** 2 + rec_vec[2 * n_f :] ** 2)
            q25, q75 = self.regional_q_edges_
            s_vec_f = np.where(
                pred_spd_f <= q25,
                self.regional_scales_["wake_low_speed_q25"],
                np.where(
                    pred_spd_f >= q75,
                    self.regional_scales_["freestream_high_q75"],
                    self.regional_scales_["mid_shear_layer"],
                ),
            )
            conf_mult_vec = np.tile(s_vec_f, 3)
            extra_mult = float(max(1.0, innov_ratio, 1.0 + 0.65 * (n_flagged / max(n_act, 1))))
            adaptive_mult = float(extra_mult * np.mean(s_vec_f))
            var_vec = np.maximum(base_var_fluid * (extra_mult * conf_mult_vec) ** 2, 1e-4)
        else:
            adaptive_mult = float(
                max(1.0, innov_ratio, 1.0 + 0.65 * (n_flagged / max(n_act, 1))) * self.conformal_scale
            )
            var_vec = np.maximum(base_var_fluid * (adaptive_mult**2), 1e-4)

        su = np.zeros(shape, dtype=np.float64)
        sv = np.zeros(shape, dtype=np.float64)
        sw = np.zeros(shape, dtype=np.float64)
        sd = np.sqrt(var_vec)
        su[fluid], sv[fluid], sw[fluid] = sd[:n_f], sd[n_f : 2 * n_f], sd[2 * n_f :]

        # Per-sensor diagnostic table (reading, expected, innov_z, flagged, reason)
        expected_vec = (self.mean_vec_[row_idx] + m_mat @ a_hat).reshape(3, n_act).T
        usable_indices = np.flatnonzero(obs.usable_mask)
        usable_pos_map = {int(orig_i): pos for pos, orig_i in enumerate(usable_indices)}
        sensor_diagnostics: list[dict] = []
        for orig_i, sid in enumerate(obs.network.sensor_ids):
            if orig_i in usable_pos_map:
                pos = usable_pos_map[orig_i]
                z_i = float(sensor_z[pos])
                flagged_i = not bool(clean_mask[pos])
                if bool(temp_stuck_mask[pos]):
                    reason = f"temporal stuck sample (||du||<{self.temporal_stuck_tol:.1e} m/s)"
                elif flagged_i:
                    reason = f"innovation z={z_i:.2f} > {self.innov_thresh:.2f}"
                else:
                    reason = "consistent with POD prior"
                sensor_diagnostics.append(
                    {
                        "id": sid,
                        "reading": [round(float(v), 3) for v in vals[pos]],
                        "expected": [round(float(v), 3) for v in expected_vec[pos]],
                        "innov_z": round(z_i, 3),
                        "flagged": flagged_i,
                        "reason": reason,
                    }
                )
            else:
                sensor_diagnostics.append(
                    {
                        "id": sid,
                        "reading": None,
                        "expected": None,
                        "innov_z": None,
                        "flagged": True,
                        "reason": "missing/dropout (NaN)",
                    }
                )

        latency_ms = (time.perf_counter() - t0) * 1e3
        result = _finalize_result(
            self.name,
            template,
            obs,
            u_hat,
            v_hat,
            w_hat,
            su,
            sv,
            sw,
            clean_pts,
            latency_ms,
            notes={
                "n_modes": r,
                "ridge": self.ridge,
                "n_flagged_faults": n_flagged,
                "flagged_sensor_ids": flagged_ids,
                "innov_ratio": round(innov_ratio, 3),
                "uncertainty_multiplier": round(adaptive_mult, 3),
                "conformal_scale": round(self.conformal_scale, 3),
                "raw_conformal_scale": round(self.raw_conformal_scale, 3),
                "regional_scales": {k: round(v, 3) for k, v in self.regional_scales_.items()} if self.regional_scales_ else None,
                "innov_thresh_used": round(self.innov_thresh, 3),
                "obs_std_mps": round(obs_std, 4),
                "sensor_diagnostics": sensor_diagnostics,
            },
        )
        # Enforce honest fault-aware validity downgrading with explicit reasons
        reasons: list[str] = []
        n_dropped = int(obs.network.n_sensors - n_act)
        if n_dropped > 0:
            reasons.append(f"{n_dropped} sensor(s) dropped out")
        if n_flagged > 0:
            reasons.append(f"{n_flagged} sensor(s) flagged by screening (z>{self.innov_thresh:.2f})")
        if self.abstain_on_mult and innov_ratio >= self.abstain_innov_ratio_thresh:
            reasons.append(f"unscaled innovation ratio {innov_ratio:.2f} >= {self.abstain_innov_ratio_thresh:.2f}")
        if result.validity_flag == ValidityFlag.DEGRADED and not reasons:
            reasons.append("coverage radius or sigma ratio exceeded in part of domain")
        if fault_frac >= 0.5 or (self.abstain_on_mult and innov_ratio >= self.abstain_innov_ratio_thresh):
            result.validity_flag = ValidityFlag.ABSTAIN
            if fault_frac >= 0.5:
                reasons.append(f"fault fraction {fault_frac:.0%} >= 50%")
        elif n_flagged >= self.min_flagged_for_degraded or fault_frac > 0.2:
            if result.validity_flag == ValidityFlag.VALID:
                result.validity_flag = ValidityFlag.DEGRADED
        result.notes["validity_reason"] = "; ".join(reasons) if reasons else "all sensors consistent and coverage adequate"
        return result
