"""Formal data contracts for PHI-FLOW (Architecture Specification v1.0).

All physics, CFD, sensor, reconstruction, and trajectory operations use strict
right-handed local ENU coordinates in SI units (meters, seconds, m/s, Pa).
Conversion to/from WGS84 occurs strictly at the geospatial visualization boundary.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
import json
from pathlib import Path
from typing import Any

import numpy as np

# WGS84 ellipsoid constants
_WGS84_A = 6378137.0
_WGS84_F = 1.0 / 298.257223563
_WGS84_E2 = _WGS84_F * (2.0 - _WGS84_F)


class SensorHealth(str, Enum):
    """Health status of a physical or virtual sensor observation."""

    OK = "OK"
    DROPOUT = "DROPOUT"
    STUCK = "STUCK"
    SPIKE = "SPIKE"
    BIASED = "BIASED"
    DEGRADED = "DEGRADED"


class ValidityFlag(str, Enum):
    """Operational validity state of a reconstructed flow field or query."""

    VALID = "VALID"
    DEGRADED = "DEGRADED"
    ABSTAIN = "ABSTAIN"


VALID_SOURCE_TYPES = frozenset(
    {
        "SYNTHETIC_ANALYTICAL_BASELINE",
        "CFD_RANS",
        "CFD_URANS",
        "CFD_IDDES",
        "CFD_LES",
        "WIND_TUNNEL",
        "FIELD",
    }
)


@dataclass(frozen=True)
class CoordinateFrame:
    """Contract 1: Shared local ENU coordinate and time reference."""

    name: str = "canonical_enu"
    frame_type: str = "ENU"
    length_unit: str = "m"
    time_unit: str = "s"
    origin_lat_deg: float = 45.4781  # Reference placeholder (Politecnico di Milano area)
    origin_lon_deg: float = 9.2273
    origin_alt_m: float = 122.0
    altitude_datum: str = "AGL"
    t0_iso: str = field(
        default_factory=lambda: datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc).isoformat()
    )

    def __post_init__(self) -> None:
        if self.frame_type != "ENU":
            raise ValueError(f"PHI-FLOW core requires frame_type='ENU', got {self.frame_type!r}")
        if self.length_unit != "m" or self.time_unit != "s":
            raise ValueError("PHI-FLOW core requires SI units ('m', 's').")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _geodetic_to_ecef(lat_deg: np.ndarray, lon_deg: np.ndarray, alt_m: np.ndarray) -> np.ndarray:
    lat = np.deg2rad(lat_deg)
    lon = np.deg2rad(lon_deg)
    sin_lat = np.sin(lat)
    cos_lat = np.cos(lat)
    n_val = _WGS84_A / np.sqrt(1.0 - _WGS84_E2 * sin_lat**2)
    x = (n_val + alt_m) * cos_lat * np.cos(lon)
    y = (n_val + alt_m) * cos_lat * np.sin(lon)
    z = (n_val * (1.0 - _WGS84_E2) + alt_m) * sin_lat
    return np.stack([x, y, z], axis=-1)


def _ecef_to_geodetic(ecef: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x, y, z = ecef[..., 0], ecef[..., 1], ecef[..., 2]
    lon = np.arctan2(y, x)
    p = np.hypot(x, y)
    # Bowring's / iterative exact conversion (5 iterations -> sub-nm precision)
    lat = np.arctan2(z, p * (1.0 - _WGS84_E2))
    for _ in range(5):
        sin_lat = np.sin(lat)
        n_val = _WGS84_A / np.sqrt(1.0 - _WGS84_E2 * sin_lat**2)
        alt = p / np.maximum(np.cos(lat), 1e-12) - n_val
        lat = np.arctan2(z, p * (1.0 - _WGS84_E2 * n_val / np.maximum(n_val + alt, 1e-12)))
    sin_lat = np.sin(lat)
    n_val = _WGS84_A / np.sqrt(1.0 - _WGS84_E2 * sin_lat**2)
    # Handle poles cleanly
    cos_lat = np.cos(lat)
    alt = np.where(np.abs(cos_lat) > 1e-9, p / np.where(np.abs(cos_lat) > 1e-9, cos_lat, 1.0) - n_val, np.abs(z) - _WGS84_A * np.sqrt(1.0 - _WGS84_E2))
    return np.rad2deg(lat), np.rad2deg(lon), alt


def _enu_rotation(lat0_deg: float, lon0_deg: float) -> np.ndarray:
    lat0 = np.deg2rad(lat0_deg)
    lon0 = np.deg2rad(lon0_deg)
    sl, cl = np.sin(lat0), np.cos(lat0)
    so, co = np.sin(lon0), np.cos(lon0)
    return np.array(
        [
            [-so, co, 0.0],
            [-sl * co, -sl * so, cl],
            [cl * co, cl * so, sl],
        ],
        dtype=np.float64,
    )


def enu_to_wgs84(points_enu: np.ndarray, frame: CoordinateFrame) -> np.ndarray:
    """Convert local ENU points (..., 3) in meters to WGS84 (lat_deg, lon_deg, alt_m)."""
    pts = np.asarray(points_enu, dtype=np.float64)
    rot = _enu_rotation(frame.origin_lat_deg, frame.origin_lon_deg)
    origin_ecef = _geodetic_to_ecef(
        np.array(frame.origin_lat_deg),
        np.array(frame.origin_lon_deg),
        np.array(frame.origin_alt_m),
    )
    ecef = pts @ rot + origin_ecef
    lat, lon, alt = _ecef_to_geodetic(ecef)
    return np.stack([lat, lon, alt], axis=-1)


def wgs84_to_enu(points_wgs84: np.ndarray, frame: CoordinateFrame) -> np.ndarray:
    """Convert WGS84 (lat_deg, lon_deg, alt_m) points (..., 3) to local ENU meters."""
    pts = np.asarray(points_wgs84, dtype=np.float64)
    rot = _enu_rotation(frame.origin_lat_deg, frame.origin_lon_deg)
    origin_ecef = _geodetic_to_ecef(
        np.array(frame.origin_lat_deg),
        np.array(frame.origin_lon_deg),
        np.array(frame.origin_alt_m),
    )
    ecef = _geodetic_to_ecef(pts[..., 0], pts[..., 1], pts[..., 2])
    return (ecef - origin_ecef) @ rot.T


@dataclass
class ExperimentProvenance:
    """Traceability record attached to every dataset, reconstruction, and benchmark."""

    case_id: str
    source_type: str
    solver: str
    solver_version: str = "0.1.0"
    geometry_name: str = ""
    boundary_conditions: dict[str, Any] = field(default_factory=dict)
    mesh_info: dict[str, Any] = field(default_factory=dict)
    seed: int = 0
    is_synthetic: bool = True
    notes: str = ""

    def __post_init__(self) -> None:
        if self.source_type not in VALID_SOURCE_TYPES:
            raise ValueError(
                f"Invalid source_type={self.source_type!r}; expected one of {sorted(VALID_SOURCE_TYPES)}"
            )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FlowField:
    """Contract 2: Regular 3D flow field on a local ENU grid."""

    frame: CoordinateFrame
    x: np.ndarray  # (nx,)
    y: np.ndarray  # (ny,)
    z: np.ndarray  # (nz,)
    u: np.ndarray  # (nx, ny, nz)
    v: np.ndarray  # (nx, ny, nz)
    w: np.ndarray  # (nx, ny, nz)
    solid_mask: np.ndarray  # (nx, ny, nz) bool, True inside buildings
    provenance: ExperimentProvenance
    p: np.ndarray | None = None
    sdf: np.ndarray | None = None
    timestamp_s: float = 0.0

    def __post_init__(self) -> None:
        expected = (len(self.x), len(self.y), len(self.z))
        for name, arr in [
            ("u", self.u),
            ("v", self.v),
            ("w", self.w),
            ("solid_mask", self.solid_mask),
        ]:
            if arr.shape != expected:
                raise ValueError(f"FlowField.{name} has shape {arr.shape}, expected {expected}")
        if self.p is not None and self.p.shape != expected:
            raise ValueError(f"FlowField.p has shape {self.p.shape}, expected {expected}")
        if self.sdf is not None and self.sdf.shape != expected:
            raise ValueError(f"FlowField.sdf has shape {self.sdf.shape}, expected {expected}")
        if not (np.all(np.diff(self.x) > 0) and np.all(np.diff(self.y) > 0) and np.all(np.diff(self.z) > 0)):
            raise ValueError("Grid coordinate arrays x, y, z must be strictly increasing.")

    @property
    def shape(self) -> tuple[int, int, int]:
        return (len(self.x), len(self.y), len(self.z))

    @property
    def fluid_mask(self) -> np.ndarray:
        return ~self.solid_mask

    @property
    def speed(self) -> np.ndarray:
        return np.sqrt(self.u**2 + self.v**2 + self.w**2)

    @property
    def grid_points(self) -> np.ndarray:
        """Return all ENU grid coordinates as (nx*ny*nz, 3)."""
        xx, yy, zz = np.meshgrid(self.x, self.y, self.z, indexing="ij")
        return np.column_stack([xx.ravel(), yy.ravel(), zz.ravel()])

    @property
    def velocity_stack(self) -> np.ndarray:
        """Return velocity components as (nx, ny, nz, 3)."""
        return np.stack([self.u, self.v, self.w], axis=-1)

    @property
    def reference_speed(self) -> float:
        vals = self.speed[self.fluid_mask]
        return float(np.percentile(vals, 95)) if vals.size else 1.0


def save_flow_field_npz(field_obj: FlowField, path: str | Path) -> Path:
    """Persist a FlowField cleanly to a compressed .npz + sidecar metadata JSON."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    arrays: dict[str, np.ndarray] = {
        "x": field_obj.x,
        "y": field_obj.y,
        "z": field_obj.z,
        "u": field_obj.u,
        "v": field_obj.v,
        "w": field_obj.w,
        "solid_mask": field_obj.solid_mask.astype(np.uint8),
        "timestamp_s": np.array([field_obj.timestamp_s], dtype=np.float64),
    }
    if field_obj.p is not None:
        arrays["p"] = field_obj.p
    if field_obj.sdf is not None:
        arrays["sdf"] = field_obj.sdf
    np.savez_compressed(out_path, **arrays)

    meta_path = out_path.with_suffix(".meta.json")
    meta = {
        "contract_version": "1.0.0",
        "frame": field_obj.frame.to_dict(),
        "provenance": field_obj.provenance.to_dict(),
        "timestamp_s": float(field_obj.timestamp_s),
        "shape": list(field_obj.shape),
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return out_path


def load_flow_field_npz(path: str | Path) -> FlowField:
    """Load a FlowField written by save_flow_field_npz."""
    in_path = Path(path)
    meta_path = in_path.with_suffix(".meta.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    frame = CoordinateFrame(**meta["frame"])
    provenance = ExperimentProvenance(**meta["provenance"])
    with np.load(in_path) as data:
        return FlowField(
            frame=frame,
            x=data["x"],
            y=data["y"],
            z=data["z"],
            u=data["u"],
            v=data["v"],
            w=data["w"],
            solid_mask=data["solid_mask"].astype(bool),
            provenance=provenance,
            p=data["p"] if "p" in data else None,
            sdf=data["sdf"] if "sdf" in data else None,
            timestamp_s=float(data["timestamp_s"][0]) if "timestamp_s" in data else 0.0,
        )


@dataclass
class SensorNetwork:
    """Contract 3a: Static metadata for a virtual or physical sensor network."""

    sensor_ids: list[str]
    positions_enu: np.ndarray  # (N, 3) meters
    sensor_types: list[str]
    placement_strategy: str
    sampling_rate_hz: float
    reference_case_id: str
    grid_indices: np.ndarray | None = None  # optional (N, 3) i,j,k indices

    def __post_init__(self) -> None:
        self.positions_enu = np.asarray(self.positions_enu, dtype=np.float64)
        n = len(self.sensor_ids)
        if self.positions_enu.shape != (n, 3):
            raise ValueError(f"positions_enu shape {self.positions_enu.shape} != ({n}, 3)")
        if len(self.sensor_types) != n:
            raise ValueError("sensor_types length must match sensor_ids length.")

    @property
    def n_sensors(self) -> int:
        return len(self.sensor_ids)


@dataclass
class SensorObservation:
    """Contract 3b: Time-stamped sparse observations with explicit noise and fault flags."""

    network: SensorNetwork
    values: np.ndarray  # (N, 3) m/s, NaN for DROPOUT
    noise_std: np.ndarray  # (N, 3) m/s
    health_state: list[SensorHealth]
    timestamp_s: float = 0.0
    is_synthetic: bool = True
    noise_model: str = "gaussian_white"
    fault_scenario: str = "clean"
    seed: int = 0

    def __post_init__(self) -> None:
        n = self.network.n_sensors
        self.values = np.asarray(self.values, dtype=np.float64)
        self.noise_std = np.asarray(self.noise_std, dtype=np.float64)
        if self.values.shape != (n, 3) or self.noise_std.shape != (n, 3):
            raise ValueError(f"Observation arrays must have shape ({n}, 3).")
        if len(self.health_state) != n:
            raise ValueError("health_state length must match sensor count.")

    @property
    def usable_mask(self) -> np.ndarray:
        """Boolean mask of sensors that have finite values (not DROPOUT)."""
        return np.all(np.isfinite(self.values), axis=1) & np.array(
            [h != SensorHealth.DROPOUT for h in self.health_state], dtype=bool
        )

    @property
    def ok_mask(self) -> np.ndarray:
        """Boolean mask of truly healthy sensors (ground-truth diagnostic)."""
        return np.array([h == SensorHealth.OK for h in self.health_state], dtype=bool)


@dataclass
class ReconstructionResult:
    """Contract 4: 3D reconstructed flow field with first-class uncertainty & validity."""

    method_name: str
    u_hat: np.ndarray
    v_hat: np.ndarray
    w_hat: np.ndarray
    sigma_u: np.ndarray
    sigma_v: np.ndarray
    sigma_w: np.ndarray
    div_residual_norm: float
    wall_penetration_mps: float
    validity_flag: ValidityFlag
    validity_map: np.ndarray  # uint8: 2=VALID, 1=DEGRADED, 0=ABSTAIN
    latency_ms: float
    n_sensors_used: int
    notes: dict[str, Any] = field(default_factory=dict)

    @property
    def speed_hat(self) -> np.ndarray:
        return np.sqrt(self.u_hat**2 + self.v_hat**2 + self.w_hat**2)

    @property
    def sigma_speed(self) -> np.ndarray:
        return np.sqrt(self.sigma_u**2 + self.sigma_v**2 + self.sigma_w**2)


@dataclass
class ValidationReport:
    """Contract 5: Quantitative evaluation strictly on withheld fluid reference points."""

    method_name: str
    placement_strategy: str
    fault_scenario: str
    n_sensors_total: int
    n_sensors_used: int
    n_eval_points: int
    rmse_speed: float
    mae_speed: float
    nrmse_speed: float
    rmse_u: float
    rmse_v: float
    rmse_w: float
    cosine_similarity: float
    region_rmse: dict[str, float]
    div_residual_norm: float
    wall_penetration_mps: float
    picp_90: float
    picp_95: float
    mpiw_90: float
    mpiw_95: float
    gaussian_nll: float
    error_sigma_spearman: float
    latency_ms: float
    validity_flag: str
    provenance: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
