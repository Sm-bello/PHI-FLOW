"""Canonical synthetic analytical urban flow baseline and OpenFOAM sample loader.

IMPORTANT:
Fields produced by `generate_analytical_urban_flow` are strictly labelled
`SYNTHETIC_ANALYTICAL_BASELINE`. They provide fast, deterministic, physically
motivated test fixtures for CPU-first verification and benchmarking, and must
NEVER be presented as converged CFD solutions or experimental validation data.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Sequence

import numpy as np

from phi_flow.contracts import CoordinateFrame, ExperimentProvenance, FlowField
from phi_flow.geometry import UrbanGeometry

_VON_KARMAN = 0.41


def _abl_speed(z: np.ndarray, u_ref: float, z_ref: float, z0: float) -> np.ndarray:
    z_safe = np.maximum(z, 0.05)
    return u_ref * np.log((z_safe + z0) / z0) / np.log((z_ref + z0) / z0)


def _gust_modulation_factor(modulation: str, t_s: float, period_s: float, phase_deg: float) -> float:
    """Dimensionless gust envelope in [0, 1] applied to ``gust_amplitude`` at time ``t_s``.

    - ``"none"``: steady (constant) gust, factor 1.0 — preserves the legacy behaviour.
    - ``"sinusoidal"``: smooth oscillation 0..1 with the given period/phase.
    - ``"pulse"``: 25% duty-cycle gust burst each period.
    """
    if modulation == "none":
        return 1.0
    if modulation == "sinusoidal":
        return float(0.5 * (1.0 + np.sin(2.0 * np.pi * t_s / max(period_s, 1e-6) + np.deg2rad(phase_deg))))
    if modulation == "pulse":
        phase = (t_s / max(period_s, 1e-6)) % 1.0
        return 1.0 if phase < 0.25 else 0.0
    raise ValueError(f"Unknown gust_modulation={modulation!r}; expected 'none', 'sinusoidal' or 'pulse'.")


def generate_analytical_urban_flow(
    geometry: UrbanGeometry,
    nx: int = 34,
    ny: int = 22,
    nz: int = 14,
    u_ref: float = 8.0,
    z_ref: float = 20.0,
    z0: float = 0.5,
    wind_dir_deg: float = 0.0,
    gust_amplitude: float = 0.0,
    seed: int = 42,
    case_id: str | None = None,
    *,
    timestamp_s: float = 0.0,
    gust_modulation: str = "none",
    gust_period_s: float = 10.0,
    gust_phase_deg: float = 0.0,
    wind_dir_ramp_deg_per_s: float = 0.0,
) -> FlowField:
    """Generate a physically motivated 3D urban flow field with ABL shear, speedup & wakes.

    Parameters
    ----------
    wind_dir_deg:
        Direction the wind blows TOWARD in ENU at ``t = 0`` (0 deg = +x East, 90 deg = +y North).
    gust_amplitude:
        Optional localized coherent gust perturbation magnitude (m/s).
    timestamp_s:
        Simulation time of this snapshot (s), stored on ``FlowField.timestamp_s`` and used by the
        time-varying modulation below.
    gust_modulation:
        ``"none"`` (steady), ``"sinusoidal"`` or ``"pulse"``. Modulates ``gust_amplitude`` over time.
    gust_period_s:
        Period of the gust modulation (s).
    gust_phase_deg:
        Phase offset of the sinusoidal gust modulation (deg).
    wind_dir_ramp_deg_per_s:
        Slow wind-direction ramp (deg/s) applied on top of ``wind_dir_deg``: direction(t) =
        wind_dir_deg + wind_dir_ramp_deg_per_s * t. Models veering / transient wind shifts.
    """
    x, y, z = geometry.make_grid(nx=nx, ny=ny, nz=nz)
    xx, yy, zz = np.meshgrid(x, y, z, indexing="ij")
    sdf = geometry.compute_sdf(x, y, z)
    solid_mask = sdf <= 0.0

    t_s = float(timestamp_s)
    # Time-varying effective boundary conditions (steady when all modulation params are default)
    eff_wind_dir = wind_dir_deg + wind_dir_ramp_deg_per_s * t_s
    gust_factor = _gust_modulation_factor(gust_modulation, t_s, gust_period_s, gust_phase_deg)
    eff_gust_amplitude = gust_amplitude * gust_factor

    # Unit flow direction vector in XY
    th = np.deg2rad(eff_wind_dir)
    ex, ey = np.cos(th), np.sin(th)
    px, py = -ey, ex  # cross-wind unit vector

    u_abl = _abl_speed(zz, u_ref=u_ref, z_ref=z_ref, z0=z0)
    u = u_abl * ex
    v = u_abl * ey
    w = np.zeros_like(u)
    p = np.zeros_like(u)

    rho = 1.225
    for b in geometry.buildings:
        cx, cy = b.center_xy
        # Coordinates relative to building in wind-aligned frame (s=along, n=across)
        dx = xx - cx
        dy = yy - cy
        s = dx * ex + dy * ey
        n = dx * px + dy * py
        h = b.height
        # Projected width/depth in wind-aligned coordinates
        d_s = abs(ex) * b.width_x + abs(ey) * b.width_y
        d_n = abs(px) * b.width_x + abs(py) * b.width_y
        half_s = 0.5 * d_s
        half_n = 0.5 * d_n

        # Smooth height mask (active below 1.6 H)
        z_norm = zz / h
        h_mask = np.exp(-np.maximum(z_norm - 0.9, 0.0) ** 2 / (0.45**2))

        # 1. Windward stagnation & lateral deflection
        upwind = np.exp(-((s + half_s) / (0.85 * half_s + 2.0)) ** 2) * np.exp(
            -(n / (half_n + 4.0)) ** 2
        )
        stagnation_weight = np.where(s < 0.0, upwind * h_mask, 0.0)
        u_mag_local = u_abl * (1.0 - 0.65 * stagnation_weight)
        # Deflect sideways and upward near windward face
        deflect_n = 0.38 * u_abl * np.tanh(n / (0.5 * half_n + 1.5)) * stagnation_weight
        upwash_w = 0.28 * u_abl * np.sin(np.clip(z_norm, 0.0, 1.0) * np.pi) * stagnation_weight

        # 2. Corner & rooftop speedup
        corner = np.exp(-((np.abs(n) - (half_n + 0.35 * d_n)) / (0.45 * d_n + 2.0)) ** 2) * np.exp(
            -(s / (0.9 * d_s + 3.0)) ** 2
        )
        roof_speedup = np.exp(-((z_norm - 1.12) / 0.28) ** 2) * np.exp(
            -(s / (0.8 * d_s + 3.0)) ** 2
        ) * np.exp(-(n / (half_n + 3.0)) ** 2)
        speedup = 0.32 * corner * h_mask + 0.25 * roof_speedup

        # 3. Leeward recirculation wake cavity (velocity deficit + reversed flow + vortex)
        wake_len = 2.4 * min(h, 25.0)
        s_wake = np.maximum(s - half_s, 0.0)
        in_wake = s > half_s
        decay_s = np.where(in_wake, np.exp(-s_wake / wake_len), 0.0)
        core_n = np.exp(-(n / (half_n + 0.18 * s_wake + 2.0)) ** 2)
        core_z = np.clip(1.0 - (z_norm / 1.15) ** 2, 0.0, 1.0)
        deficit = 1.18 * decay_s * core_n * np.sqrt(core_z) * np.where(in_wake, 1.0, 0.0)

        # Leeward cavity vertical vortex (upward near building face, downward further downstream)
        wake_w = (
            -0.24
            * u_abl
            * np.where(in_wake, np.sin(np.clip(s_wake / (0.55 * wake_len), 0.0, 1.0) * np.pi), 0.0)
            * np.exp(-s_wake / wake_len)
            * core_n
            * np.sin(np.clip(z_norm, 0.0, 1.0) * np.pi)
        )
        # Small lateral recirculation swirl
        wake_n = (
            0.16
            * u_abl
            * np.where(in_wake, np.exp(-s_wake / (0.8 * wake_len)), 0.0)
            * (n / (half_n + 3.0))
            * np.exp(-(n / (half_n + 4.0)) ** 2)
            * core_z
        )

        # Combine building perturbations in wind-aligned frame
        s_vel = u_mag_local * (1.0 + speedup - deficit) - u_abl
        n_vel = deflect_n + wake_n
        u = u + s_vel * ex + n_vel * px
        v = v + s_vel * ey + n_vel * py
        w = w + upwash_w + wake_w

        # Bernoulli-inspired qualitative pressure field (windward +, roof/wake -)
        q_dyn = 0.5 * rho * u_abl**2
        p = p + q_dyn * (0.8 * stagnation_weight - 0.55 * speedup - 0.45 * decay_s * core_n * core_z)

    # Smooth boundary layer damping close to solid walls (soft no-slip envelope)
    wall_blend = np.clip(sdf / 2.0, 0.0, 1.0)
    u = u * wall_blend
    v = v * wall_blend
    w = w * wall_blend

    # Optional localized coherent gust (steady or time-modulated, e.g. transient corridor gust)
    if eff_gust_amplitude != 0.0:
        x_g = 0.4 * (x[0] + x[-1]) + 15.0
        y_g = 0.0
        z_g = min(0.75 * geometry.max_height, z[-1] - 5.0)
        g_env = np.exp(-((xx - x_g) / 14.0) ** 2 - ((yy - y_g) / 10.0) ** 2 - ((zz - z_g) / 7.0) ** 2)
        u = u + eff_gust_amplitude * g_env * ex
        v = v + eff_gust_amplitude * g_env * ey
        w = w - 0.35 * eff_gust_amplitude * g_env

    # Enforce hard no-slip inside solid buildings
    u[solid_mask] = 0.0
    v[solid_mask] = 0.0
    w[solid_mask] = 0.0
    p[solid_mask] = 0.0

    unsteady = gust_modulation != "none" or wind_dir_ramp_deg_per_s != 0.0
    time_suffix = f"_t{t_s:g}s" if (unsteady or t_s != 0.0) else ""
    prov = ExperimentProvenance(
        case_id=case_id
        or f"{geometry.name}_u{u_ref:.1f}_dir{wind_dir_deg:.0f}"
        + ("_unsteady" if unsteady else "")
        + time_suffix,
        source_type="SYNTHETIC_ANALYTICAL_BASELINE",
        solver="phi_flow.reference.generate_analytical_urban_flow",
        solver_version="0.1.0",
        geometry_name=geometry.name,
        boundary_conditions={
            "u_ref_mps": u_ref,
            "z_ref_m": z_ref,
            "z0_m": z0,
            "wind_dir_deg_toward": wind_dir_deg,
            "wind_dir_deg_toward_at_t": eff_wind_dir,
            "wind_dir_ramp_deg_per_s": wind_dir_ramp_deg_per_s,
            "gust_amplitude_mps": gust_amplitude,
            "gust_amplitude_at_t_mps": eff_gust_amplitude,
            "gust_modulation": gust_modulation,
            "gust_period_s": gust_period_s,
            "gust_phase_deg": gust_phase_deg,
            "abl_profile": "neutral_log_law",
        },
        mesh_info={"nx": nx, "ny": ny, "nz": nz, "n_solid": int(solid_mask.sum()), "n_fluid": int((~solid_mask).sum())},
        seed=seed,
        is_synthetic=True,
        notes=(
            "Analytical canonical urban-flow baseline for CPU-first testing and benchmarking. "
            "NOT a converged Navier-Stokes CFD solution."
            + (" Time-varying snapshot (gust modulation / direction ramp)." if unsteady else "")
        ),
    )

    return FlowField(
        frame=geometry.frame,
        x=x,
        y=y,
        z=z,
        u=u,
        v=v,
        w=w,
        solid_mask=solid_mask,
        provenance=prov,
        p=p,
        sdf=sdf,
        timestamp_s=t_s,
    )


def generate_unsteady_flow_sequence(
    geometry: UrbanGeometry,
    times_s: Sequence[float],
    nx: int = 34,
    ny: int = 22,
    nz: int = 14,
    u_ref: float = 8.0,
    z_ref: float = 20.0,
    z0: float = 0.5,
    wind_dir_deg: float = 0.0,
    gust_amplitude: float = 0.0,
    gust_modulation: str = "sinusoidal",
    gust_period_s: float = 10.0,
    gust_phase_deg: float = 0.0,
    wind_dir_ramp_deg_per_s: float = 0.0,
    seed: int = 42,
    case_id: str | None = None,
) -> list[FlowField]:
    """Generate a sequence of snapshots at the given times, each stamped with ``timestamp_s``.

    All snapshots share the grid and geometry (required for offline POD training), while the
    effective wind direction and gust amplitude evolve with time according to the modulation
    parameters. Useful as synthetic unsteady reference fields for reconstruction benchmarks.
    """
    times = [float(t) for t in times_s]
    if len(times) < 1:
        raise ValueError("times_s must be non-empty.")
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("times_s must be strictly increasing.")

    fields: list[FlowField] = []
    for k, t in enumerate(times):
        step_case_id = (
            case_id
            if case_id is not None and len(times) == 1
            else f"{case_id or geometry.name}_unsteady_t{t:g}s"
        )
        fields.append(
            generate_analytical_urban_flow(
                geometry=geometry,
                nx=nx,
                ny=ny,
                nz=nz,
                u_ref=u_ref,
                z_ref=z_ref,
                z0=z0,
                wind_dir_deg=wind_dir_deg,
                gust_amplitude=gust_amplitude,
                seed=seed + k,
                case_id=step_case_id,
                timestamp_s=t,
                gust_modulation=gust_modulation,
                gust_period_s=gust_period_s,
                gust_phase_deg=gust_phase_deg,
                wind_dir_ramp_deg_per_s=wind_dir_ramp_deg_per_s,
            )
        )
    return fields


def generate_training_snapshot_library(
    geometry: UrbanGeometry,
    nx: int = 34,
    ny: int = 22,
    nz: int = 14,
    u_refs: tuple[float, ...] = (5.0, 7.0, 9.0, 11.0),
    wind_dirs_deg: tuple[float, ...] = (-25.0, -10.0, 10.0, 25.0),
) -> list[FlowField]:
    """Generate a held-apart snapshot library for POD/ROM basis training.

    Deliberately excludes 0 deg / 8.0 m/s by default so evaluation on
    (u_ref=8.0, wind_dir=0.0) tests genuine interpolation/out-of-sample reconstruction
    rather than memorizing the test snapshot.
    """
    snaps: list[FlowField] = []
    idx = 0
    for u_r in u_refs:
        for w_dir in wind_dirs_deg:
            snaps.append(
                generate_analytical_urban_flow(
                    geometry=geometry,
                    nx=nx,
                    ny=ny,
                    nz=nz,
                    u_ref=u_r,
                    wind_dir_deg=w_dir,
                    seed=100 + idx,
                    case_id=f"train_{geometry.name}_u{u_r:.1f}_d{w_dir:.0f}",
                )
            )
            idx += 1
    return snaps


def load_openfoam_sample_csv(
    csv_path: str | Path,
    frame: CoordinateFrame | None = None,
    case_id: str = "openfoam_case",
    source_type: str = "CFD_RANS",
    geometry: UrbanGeometry | None = None,
    boundary_conditions: dict | None = None,
    mesh_info: dict | None = None,
) -> FlowField:
    """Load a regular-grid OpenFOAM/ParaView CSV export into a FlowField.

    Supports both:
      - ``x,y,z,u,v,w[,p,solid]``
      - OpenFOAM v2406 ``sampleDict`` cloud CSV: ``x,y,z[,k,p],U_0,U_1,U_2``
    Applies solid building masking from ``geometry`` when provided and fills
    missing/un-sampled solid interiors with exact zeros (no-slip).
    """
    path = Path(csv_path)
    rows: list[dict[str, float]] = []
    with path.open("r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            parsed: dict[str, float] = {}
            for k, v in row.items():
                if k is None or v is None or v.strip() == "":
                    continue
                try:
                    parsed[k.strip()] = float(v)
                except ValueError:
                    parsed[k.strip()] = float("nan")
            if parsed:
                rows.append(parsed)
    if not rows:
        raise ValueError(f"Empty CSV file: {path}")

    keys = set(rows[0].keys())
    u_key, v_key, w_key = ("U_0", "U_1", "U_2") if "U_0" in keys else ("u", "v", "w")
    xs = np.array(sorted({r["x"] for r in rows}), dtype=np.float64)
    ys = np.array(sorted({r["y"] for r in rows}), dtype=np.float64)
    zs = np.array(sorted({r["z"] for r in rows}), dtype=np.float64)
    xi = {v: i for i, v in enumerate(xs)}
    yi = {v: i for i, v in enumerate(ys)}
    zi = {v: i for i, v in enumerate(zs)}
    shape = (len(xs), len(ys), len(zs))
    u = np.zeros(shape, dtype=np.float64)
    v = np.zeros(shape, dtype=np.float64)
    w = np.zeros(shape, dtype=np.float64)
    has_p = "p" in keys
    p = np.zeros(shape, dtype=np.float64) if has_p else None
    solid = np.zeros(shape, dtype=bool)
    sdf = None

    if geometry is not None:
        sdf = geometry.compute_sdf(xs, ys, zs)
        solid |= sdf <= 0.0

    for r in rows:
        idx = (xi[r["x"]], yi[r["y"]], zi[r["z"]])
        u_val, v_val, w_val = r.get(u_key, 0.0), r.get(v_key, 0.0), r.get(w_key, 0.0)
        if not (np.isfinite(u_val) and np.isfinite(v_val) and np.isfinite(w_val)):
            # OpenFOAM cloud sampling emits NaN/missing for points outside/inside solid
            solid[idx] = True
            continue
        if "solid" in r and int(r["solid"]) != 0:
            solid[idx] = True
            continue
        u[idx], v[idx], w[idx] = u_val, v_val, w_val
        if p is not None:
            p_val = r.get("p", 0.0)
            p[idx] = p_val if np.isfinite(p_val) else 0.0

    # Hard no-slip enforcement on solid mask
    u[solid] = 0.0
    v[solid] = 0.0
    w[solid] = 0.0
    if p is not None:
        p[solid] = 0.0

    prov = ExperimentProvenance(
        case_id=case_id,
        source_type=source_type,
        solver="OpenFOAM v2406 (simpleFoam, realizableKE)",
        solver_version="2406",
        geometry_name=geometry.name if geometry is not None else "",
        boundary_conditions=boundary_conditions or {},
        mesh_info=mesh_info or {"nx": len(xs), "ny": len(ys), "nz": len(zs), "n_solid": int(solid.sum())},
        is_synthetic=False,
        notes=f"Loaded from OpenFOAM CSV export: {path.name}",
    )
    return FlowField(
        frame=frame or (geometry.frame if geometry is not None else CoordinateFrame(name=f"{case_id}_enu")),
        x=xs,
        y=ys,
        z=zs,
        u=u,
        v=v,
        w=w,
        solid_mask=solid,
        provenance=prov,
        p=p,
        sdf=sdf,
    )
