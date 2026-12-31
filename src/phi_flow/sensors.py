"""Virtual sensor placement (practical + QR-optimal), noise, and fault injection."""

from __future__ import annotations

import numpy as np

from phi_flow.contracts import FlowField, SensorHealth, SensorNetwork, SensorObservation
from phi_flow.geometry import UrbanGeometry


def _nearest_fluid_indices(
    field_obj: FlowField,
    target_points: np.ndarray,
) -> np.ndarray:
    """Snap target ENU points to distinct nearest valid fluid grid nodes."""
    fluid_ijk = np.argwhere(field_obj.fluid_mask)
    fluid_xyz = np.column_stack(
        [field_obj.x[fluid_ijk[:, 0]], field_obj.y[fluid_ijk[:, 1]], field_obj.z[fluid_ijk[:, 2]]]
    )
    used: set[int] = set()
    chosen: list[np.ndarray] = []
    for pt in target_points:
        dists = np.linalg.norm(fluid_xyz - pt[None, :], axis=1)
        order = np.argsort(dists)
        for idx in order:
            if int(idx) not in used:
                used.add(int(idx))
                chosen.append(fluid_ijk[idx])
                break
    return np.array(chosen, dtype=int)


def place_sensors(
    field_obj: FlowField,
    n_sensors: int,
    strategy: str = "rooftop_perimeter",
    geometry: UrbanGeometry | None = None,
    pod_modes: np.ndarray | None = None,
    seed: int = 0,
    sampling_rate_hz: float = 10.0,
) -> SensorNetwork:
    """Build a virtual SensorNetwork over valid fluid locations.

    Strategies:
      - ``random``: uniform random fluid nodes.
      - ``uniform_grid``: space-filling deterministic stride over fluid nodes.
      - ``rooftop_perimeter``: practically deployable rooftop + wake mast locations.
      - ``wake_mast_line``: vertical masts upstream, roof-level, and leeward wake.
      - ``qr_pivoting``: Manohar et al. (2018) column-pivoted QR optimal placement
        using ``pod_modes`` (shape ``(n_fluid * 3, r)`` or ``(n_fluid, r)``).
    """
    rng = np.random.default_rng(seed)
    fluid_ijk = np.argwhere(field_obj.fluid_mask)
    n_fluid = len(fluid_ijk)
    if n_sensors <= 0 or n_sensors > n_fluid:
        raise ValueError(f"n_sensors={n_sensors} must be in [1, {n_fluid}]")

    sensor_types: list[str]
    if strategy == "random":
        pick = rng.choice(n_fluid, size=n_sensors, replace=False)
        chosen_ijk = fluid_ijk[pick]
        sensor_types = ["synthetic_probe"] * n_sensors

    elif strategy == "uniform_grid":
        # Pick evenly spaced indices across sorted fluid coordinates
        pick = np.linspace(0, n_fluid - 1, num=n_sensors, dtype=int)
        chosen_ijk = fluid_ijk[pick]
        sensor_types = ["synthetic_probe"] * n_sensors

    elif strategy == "rooftop_perimeter":
        targets: list[list[float]] = []
        x0, x1 = float(field_obj.x[1]), float(field_obj.x[-2])
        y0, y1 = float(field_obj.y[1]), float(field_obj.y[-2])
        if geometry is not None and geometry.buildings:
            for b in geometry.buildings:
                cx, cy = b.center_xy
                rz = min(b.height + 2.0, float(field_obj.z[-2]))
                # Rooftop corners + windward/leeward edge masts
                targets.extend(
                    [
                        [b.x_min - 2.0, cy, rz],
                        [b.x_max + 2.0, cy, rz],
                        [cx, b.y_min - 2.0, rz],
                        [cx, b.y_max + 2.0, rz],
                        [b.x_max + 2.0, b.y_min - 2.0, min(0.5 * b.height, rz)],
                        [b.x_max + 2.0, b.y_max + 2.0, min(0.5 * b.height, rz)],
                    ]
                )
        # Supplement with vertiport perimeter / inflow & wake masts
        n_ring = max(n_sensors, 12)
        angles = np.linspace(0.0, 2.0 * np.pi, num=n_ring, endpoint=False)
        rx = 0.42 * (x1 - x0)
        ry = 0.42 * (y1 - y0)
        xc, yc = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        heights = [
            float(field_obj.z[min(2, len(field_obj.z) - 1)]),
            float(field_obj.z[len(field_obj.z) // 2]),
            float(field_obj.z[max(len(field_obj.z) - 3, 0)]),
        ]
        for k, ang in enumerate(angles):
            targets.append([xc + rx * np.cos(ang), yc + ry * np.sin(ang), heights[k % len(heights)]])
        # Always include a few downstream wake mast points
        for frac in (0.62, 0.78):
            targets.append([x0 + frac * (x1 - x0), 0.0, heights[0]])
            targets.append([x0 + frac * (x1 - x0), 0.0, heights[1]])
        target_arr = np.array(targets, dtype=np.float64)
        chosen_ijk = _nearest_fluid_indices(field_obj, target_arr[:n_sensors])
        sensor_types = ["ultrasonic_anemometer"] * n_sensors

    elif strategy == "wake_mast_line":
        x_vals = np.linspace(float(field_obj.x[1]), float(field_obj.x[-2]), num=max(2, n_sensors // 2))
        z_vals = np.linspace(float(field_obj.z[1]), float(field_obj.z[-2]), num=2)
        targets = [[xv, 0.0, zv] for xv in x_vals for zv in z_vals]
        while len(targets) < n_sensors:
            targets.append([float(rng.uniform(field_obj.x[0], field_obj.x[-1])), 0.0, float(rng.choice(field_obj.z))])
        chosen_ijk = _nearest_fluid_indices(field_obj, np.array(targets[:n_sensors], dtype=np.float64))
        sensor_types = ["ultrasonic_anemometer"] * n_sensors

    elif strategy == "qr_pivoting":
        if pod_modes is None:
            raise ValueError("strategy='qr_pivoting' requires pod_modes from a training library.")
        # Collapse vector components into speed-magnitude sensitivity matrix (n_fluid, r)
        if pod_modes.shape[0] == 3 * n_fluid:
            blocks = pod_modes.reshape(3, n_fluid, -1)
            psi = np.sqrt(np.sum(blocks**2, axis=0))
        elif pod_modes.shape[0] == n_fluid:
            psi = pod_modes
        else:
            raise ValueError(
                f"pod_modes first dim {pod_modes.shape[0]} incompatible with n_fluid={n_fluid}"
            )
        # QR pivoting on psi @ psi.T proxy (via psi.T when r >= n_sensors or oversampled)
        from scipy.linalg import qr as scipy_qr  # noqa: PLC0415

        r = psi.shape[1]
        if n_sensors <= r:
            _, _, piv = scipy_qr(psi[:, :n_sensors].T, pivoting=True)
            pick = piv[:n_sensors]
        else:
            _, _, piv = scipy_qr(psi.T, pivoting=True)
            selected = list(piv[:r])
            rem = [i for i in range(n_fluid) if i not in set(selected)]
            extra = rng.choice(rem, size=n_sensors - r, replace=False) if rem else []
            pick = np.array(selected + list(extra), dtype=int)
        chosen_ijk = fluid_ijk[pick]
        sensor_types = ["optimal_virtual_probe"] * n_sensors

    else:
        raise ValueError(f"Unknown sensor placement strategy: {strategy!r}")

    positions = np.column_stack(
        [field_obj.x[chosen_ijk[:, 0]], field_obj.y[chosen_ijk[:, 1]], field_obj.z[chosen_ijk[:, 2]]]
    )
    sensor_ids = [f"S{idx:03d}" for idx in range(n_sensors)]
    return SensorNetwork(
        sensor_ids=sensor_ids,
        positions_enu=positions,
        sensor_types=sensor_types,
        placement_strategy=strategy,
        sampling_rate_hz=sampling_rate_hz,
        reference_case_id=field_obj.provenance.case_id,
        grid_indices=chosen_ijk,
    )


def sample_virtual_sensors(
    field_obj: FlowField,
    network: SensorNetwork,
    noise_std_mps: float = 0.0,
    bias_mps: float = 0.0,
    seed: int = 0,
    timestamp_s: float = 0.0,
) -> SensorObservation:
    """Sample velocity components from a FlowField at SensorNetwork positions."""
    rng = np.random.default_rng(seed)
    pts = network.positions_enu
    coords = (field_obj.x, field_obj.y, field_obj.z)
    from scipy.interpolate import RegularGridInterpolator  # noqa: PLC0415

    iu = RegularGridInterpolator(coords, field_obj.u, bounds_error=False, fill_value=np.nan)
    iv = RegularGridInterpolator(coords, field_obj.v, bounds_error=False, fill_value=np.nan)
    iw = RegularGridInterpolator(coords, field_obj.w, bounds_error=False, fill_value=np.nan)

    vals = np.column_stack([iu(pts), iv(pts), iw(pts)])
    noise_arr = np.full_like(vals, float(noise_std_mps))
    if noise_std_mps > 0.0:
        vals = vals + rng.normal(0.0, noise_std_mps, size=vals.shape)
    if bias_mps != 0.0:
        vals = vals + rng.normal(0.0, abs(bias_mps), size=(1, 3))

    health = [SensorHealth.OK if np.all(np.isfinite(vals[i])) else SensorHealth.DROPOUT for i in range(network.n_sensors)]
    return SensorObservation(
        network=network,
        values=vals,
        noise_std=noise_arr,
        health_state=health,
        timestamp_s=timestamp_s,
        is_synthetic=True,
        noise_model="gaussian_white" if noise_std_mps > 0 else "noiseless",
        fault_scenario="noisy" if noise_std_mps > 0 else "clean",
        seed=seed,
    )


def inject_faults(
    obs: SensorObservation,
    dropout_frac: float = 0.0,
    n_stuck: int = 0,
    n_spikes: int = 0,
    spike_magnitude_mps: float = 12.0,
    seed: int = 123,
    scenario_name: str | None = None,
) -> SensorObservation:
    """Apply reproducible sensor fault patterns (dropout, stuck-at, outliers)."""
    rng = np.random.default_rng(seed)
    n = obs.network.n_sensors
    vals = obs.values.copy()
    noise_std = obs.noise_std.copy()
    health = list(obs.health_state)

    indices = rng.permutation(n)
    cursor = 0

    n_drop = min(int(round(dropout_frac * n)), n)
    for idx in indices[cursor : cursor + n_drop]:
        vals[idx, :] = np.nan
        health[idx] = SensorHealth.DROPOUT
    cursor += n_drop

    for idx in indices[cursor : min(cursor + n_stuck, n)]:
        # Freeze at a stale, corrupted constant reading
        vals[idx, :] = np.array([0.0, 0.0, 0.0])
        health[idx] = SensorHealth.STUCK
    cursor += min(n_stuck, max(n - cursor, 0))

    for idx in indices[cursor : min(cursor + n_spikes, n)]:
        sign = rng.choice([-1.0, 1.0], size=3)
        vals[idx, :] = vals[idx, :] + sign * spike_magnitude_mps
        health[idx] = SensorHealth.SPIKE

    name = scenario_name or f"drop{int(dropout_frac * 100)}_stuck{n_stuck}_spike{n_spikes}"
    return SensorObservation(
        network=obs.network,
        values=vals,
        noise_std=noise_std,
        health_state=health,
        timestamp_s=obs.timestamp_s,
        is_synthetic=obs.is_synthetic,
        noise_model=obs.noise_model,
        fault_scenario=name,
        seed=seed,
    )


def inject_typed_faults(
    obs: SensorObservation,
    fault_type: str,
    count: int = 1,
    magnitude: float = 4.0,
    seed: int = 123,
    truth_field: FlowField | None = None,
    last_values: np.ndarray | None = None,
) -> tuple[SensorObservation, list[str]]:
    """Inject a specific fault type into ``count`` random sensors.

    Supported fault types (Phase 2):
      - ``none``: healthy baseline (false-alarm measurement)
      - ``dropout``: missing reading (NaN)
      - ``stuck_zero``: frozen at (0, 0, 0) m/s
      - ``stuck_last``: frozen at stale prior value (uses ``last_values`` or shifted reading)
      - ``spike``: impulsive outlier of vector magnitude ``magnitude`` m/s
      - ``drift``: slow cumulative drift ramp offset of magnitude ``magnitude`` m/s
      - ``bias``: constant calibration bias offset of magnitude ``magnitude`` m/s
      - ``misplaced``: reading actually sampled from another fluid point in ``truth_field``

    Returns ``(corrupted_obs, per_sensor_fault_subtype)``.
    """
    rng = np.random.default_rng(seed)
    n = obs.network.n_sensors
    vals = obs.values.copy()
    health = list(obs.health_state)
    subtypes = ["none"] * n

    if fault_type == "none" or count <= 0:
        out = SensorObservation(
            network=obs.network,
            values=vals,
            noise_std=obs.noise_std.copy(),
            health_state=health,
            timestamp_s=obs.timestamp_s,
            is_synthetic=obs.is_synthetic,
            noise_model=obs.noise_model,
            fault_scenario="fault_free",
            seed=seed,
        )
        return out, subtypes

    targets = rng.choice(n, size=min(count, n), replace=False)
    for idx in targets:
        subtypes[int(idx)] = fault_type
        if fault_type == "dropout":
            vals[idx, :] = np.nan
            health[idx] = SensorHealth.DROPOUT
        elif fault_type == "stuck_zero":
            vals[idx, :] = np.array([0.0, 0.0, 0.0])
            health[idx] = SensorHealth.STUCK
        elif fault_type == "stuck_last":
            if last_values is not None:
                vals[idx, :] = last_values[idx, :]
            else:
                # Simulate stale value from an earlier regime (shifted along random unit dir)
                dir_v = rng.normal(size=3)
                dir_v = dir_v / max(float(np.linalg.norm(dir_v)), 1e-6)
                vals[idx, :] = vals[idx, :] + dir_v * max(magnitude, 1.5)
            health[idx] = SensorHealth.STUCK
        elif fault_type == "spike":
            dir_v = rng.normal(size=3)
            dir_v = dir_v / max(float(np.linalg.norm(dir_v)), 1e-6)
            vals[idx, :] = vals[idx, :] + dir_v * magnitude
            health[idx] = SensorHealth.SPIKE
        elif fault_type == "drift":
            # Slow ramp predominantly in horizontal streamwise/crosswind components
            ramp = np.array([0.85, 0.45, 0.25], dtype=np.float64)
            ramp = ramp / np.linalg.norm(ramp)
            vals[idx, :] = vals[idx, :] + ramp * magnitude
            health[idx] = SensorHealth.BIASED
        elif fault_type == "bias":
            sign = float(rng.choice([-1.0, 1.0]))
            dir_v = np.array([1.0, 0.0, 0.0], dtype=np.float64) * sign
            vals[idx, :] = vals[idx, :] + dir_v * magnitude
            health[idx] = SensorHealth.BIASED
        elif fault_type == "misplaced":
            if truth_field is not None:
                fluid_ijk = np.argwhere(truth_field.fluid_mask)
                pick = fluid_ijk[int(rng.integers(0, len(fluid_ijk)))]
                i, j, k = int(pick[0]), int(pick[1]), int(pick[2])
                vals[idx, :] = np.array([truth_field.u[i, j, k], truth_field.v[i, j, k], truth_field.w[i, j, k]])
            else:
                other = int(rng.choice([j for j in range(n) if j != idx]))
                vals[idx, :] = obs.values[other, :]
            health[idx] = SensorHealth.DEGRADED
        else:
            raise ValueError(f"Unknown fault_type: {fault_type!r}")

    out = SensorObservation(
        network=obs.network,
        values=vals,
        noise_std=obs.noise_std.copy(),
        health_state=health,
        timestamp_s=obs.timestamp_s,
        is_synthetic=obs.is_synthetic,
        noise_model=obs.noise_model,
        fault_scenario=f"{fault_type}_n{count}_m{magnitude:.1f}",
        seed=seed,
    )
    return out, subtypes
