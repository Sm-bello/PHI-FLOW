"""Kinematic trajectory wind-exposure queries over reconstructed 3D flow fields.

NOTE: This module computes *local kinematic wind-exposure inputs* (relative wind
vector, upper-bound gust magnitude, downdraft, and validity state). It does NOT
compute unsteady rotor-wake inflow or flight-certified aircraft control responses.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from phi_flow.contracts import FlowField, ReconstructionResult, ValidityFlag


@dataclass
class TrajectoryExposure:
    """Per-waypoint kinematic wind exposure with conservative uncertainty bounds."""

    timestamps_s: np.ndarray
    positions_enu: np.ndarray
    wind_hat_enu: np.ndarray
    sigma_enu: np.ndarray
    rel_wind_enu: np.ndarray
    rel_speed_mean_mps: np.ndarray
    rel_speed_p95_mps: np.ndarray
    downdraft_mps: np.ndarray
    validity_codes: np.ndarray  # 2=VALID, 1=DEGRADED, 0=ABSTAIN
    hazard_flags: list[str]
    gust_limit_mps: float


def query_trajectory_exposure(
    template: FlowField,
    result: ReconstructionResult,
    timestamps_s: np.ndarray,
    positions_enu: np.ndarray,
    aircraft_vel_enu: np.ndarray,
    gust_limit_mps: float = 12.0,
    downdraft_limit_mps: float = 2.5,
) -> TrajectoryExposure:
    """Query reconstructed velocity and uncertainty along an ENU flight trajectory."""
    from scipy.interpolate import RegularGridInterpolator  # noqa: PLC0415

    pts = np.asarray(positions_enu, dtype=np.float64)
    vel_ac = np.asarray(aircraft_vel_enu, dtype=np.float64)
    ts = np.asarray(timestamps_s, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 3 or vel_ac.shape != pts.shape or len(ts) != len(pts):
        raise ValueError("Trajectory arrays must have matching lengths and (T, 3) position/velocity.")

    coords = (template.x, template.y, template.z)

    def _interp(arr: np.ndarray, fill: float) -> np.ndarray:
        return RegularGridInterpolator(coords, arr, bounds_error=False, fill_value=fill)(pts)

    wind = np.column_stack([_interp(result.u_hat, np.nan), _interp(result.v_hat, np.nan), _interp(result.w_hat, np.nan)])
    sig = np.column_stack([_interp(result.sigma_u, np.nan), _interp(result.sigma_v, np.nan), _interp(result.sigma_w, np.nan)])
    v_codes = np.round(
        RegularGridInterpolator(coords, result.validity_map.astype(float), method="nearest", bounds_error=False, fill_value=0.0)(pts)
    ).astype(np.uint8)

    rel_wind = vel_ac - wind
    rel_speed_mean = np.linalg.norm(rel_wind, axis=1)
    sig_mag = np.linalg.norm(sig, axis=1)
    rel_speed_p95 = rel_speed_mean + 1.6449 * sig_mag
    downdraft = np.maximum(-wind[:, 2], 0.0)

    flags: list[str] = []
    for i in range(len(pts)):
        if not np.all(np.isfinite(wind[i])) or v_codes[i] == 0 or result.validity_flag == ValidityFlag.ABSTAIN:
            flags.append("ABSTAIN")
        elif rel_speed_p95[i] > gust_limit_mps or downdraft[i] > downdraft_limit_mps:
            flags.append("CAUTION_EXCEEDANCE")
        elif v_codes[i] == 1 or result.validity_flag == ValidityFlag.DEGRADED:
            flags.append("DEGRADED")
        else:
            flags.append("CLEAR")

    return TrajectoryExposure(
        timestamps_s=ts,
        positions_enu=pts,
        wind_hat_enu=wind,
        sigma_enu=sig,
        rel_wind_enu=rel_wind,
        rel_speed_mean_mps=rel_speed_mean,
        rel_speed_p95_mps=rel_speed_p95,
        downdraft_mps=downdraft,
        validity_codes=v_codes,
        hazard_flags=flags,
        gust_limit_mps=gust_limit_mps,
    )
