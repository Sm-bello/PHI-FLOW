"""Unit, contract, physics-invariant, and end-to-end tests for phi-flow-core."""

from __future__ import annotations

import numpy as np
import pytest

from phi_flow.contracts import (
    CoordinateFrame,
    SensorHealth,
    ValidityFlag,
    enu_to_wgs84,
    load_flow_field_npz,
    save_flow_field_npz,
    wgs84_to_enu,
)
from phi_flow.exposure import query_trajectory_exposure
from phi_flow.geometry import make_building_cluster, make_isolated_building, make_urban_canyon
from phi_flow.reconstruction import (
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


def test_enu_wgs84_round_trip() -> None:
    frame = CoordinateFrame(name="polimi_test", origin_lat_deg=45.4781, origin_lon_deg=9.2273, origin_alt_m=122.0)
    pts_enu = np.array([[0.0, 0.0, 0.0], [120.5, -85.2, 35.0], [-40.0, 210.0, 12.4]])
    pts_wgs = enu_to_wgs84(pts_enu, frame)
    recovered = wgs84_to_enu(pts_wgs, frame)
    np.testing.assert_allclose(recovered, pts_enu, atol=1e-4)


def test_geometry_sdf_and_stl_export(tmp_path) -> None:
    for geom in (make_isolated_building(), make_urban_canyon(), make_building_cluster()):
        x, y, z = geom.make_grid(nx=16, ny=12, nz=10)
        sdf = geom.compute_sdf(x, y, z)
        solid = geom.solid_mask(x, y, z)
        assert np.any(solid), f"{geom.name} should have solid nodes"
        assert np.any(~solid), f"{geom.name} should have fluid nodes"
        assert np.all(sdf[solid] <= 0.0)
        stl_path = geom.export_stl(tmp_path / f"{geom.name}.stl")
        text = stl_path.read_text(encoding="utf-8")
        assert text.startswith(f"solid {geom.name}")
        assert text.count("facet normal") == 12 * len(geom.buildings)


def test_flow_field_serialization_round_trip(tmp_path) -> None:
    geom = make_isolated_building()
    ff = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8)
    assert ff.provenance.source_type == "SYNTHETIC_ANALYTICAL_BASELINE"
    assert ff.provenance.is_synthetic is True
    assert np.all(ff.u[ff.solid_mask] == 0.0)

    npz_path = save_flow_field_npz(ff, tmp_path / "case.npz")
    loaded = load_flow_field_npz(npz_path)
    np.testing.assert_allclose(loaded.u, ff.u)
    np.testing.assert_array_equal(loaded.solid_mask, ff.solid_mask)
    assert loaded.provenance.case_id == ff.provenance.case_id


def test_sensor_placement_noise_and_faults() -> None:
    geom = make_isolated_building()
    snaps = generate_training_snapshot_library(geom, nx=14, ny=10, nz=8, u_refs=(6.0, 9.0), wind_dirs_deg=(-15.0, 15.0))
    truth = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8, u_ref=8.0, wind_dir_deg=0.0)
    pod = GappyPODReconstructor(n_modes=3).fit(snaps)

    for strat in ("random", "uniform_grid", "rooftop_perimeter", "wake_mast_line", "qr_pivoting"):
        net = place_sensors(truth, n_sensors=10, strategy=strat, geometry=geom, pod_modes=pod.modes_, seed=3)
        assert net.n_sensors == 10
        obs = sample_virtual_sensors(truth, net, noise_std_mps=0.2, seed=5)
        assert obs.is_synthetic is True
        assert np.all(obs.usable_mask)

    obs_f = inject_faults(obs, dropout_frac=0.3, n_stuck=1, n_spikes=1, seed=9)
    assert obs_f.health_state.count(SensorHealth.DROPOUT) == 3
    assert obs_f.health_state.count(SensorHealth.STUCK) == 1
    assert obs_f.health_state.count(SensorHealth.SPIKE) == 1
    assert int(obs_f.usable_mask.sum()) == 7


def test_all_reconstructors_respect_contracts_and_wall_bc(tmp_path) -> None:
    geom = make_isolated_building()
    snaps = generate_training_snapshot_library(geom, nx=16, ny=12, nz=8, u_refs=(6.0, 9.0), wind_dirs_deg=(-15.0, 15.0))
    truth = generate_analytical_urban_flow(geom, nx=16, ny=12, nz=8, u_ref=8.0, wind_dir_deg=0.0)
    net = place_sensors(truth, n_sensors=12, strategy="rooftop_perimeter", geometry=geom, seed=4)
    obs = sample_virtual_sensors(truth, net, noise_std_mps=0.15, seed=6)

    models = [
        IDWReconstructor(),
        RBFReconstructor(),
        GPReconstructor(length_scale_init=20.0),
        GappyPODReconstructor(n_modes=3, ridge=0.1).fit(snaps),
    ]
    reports = []
    for m in models:
        res = m.reconstruct(truth, obs)
        assert res.u_hat.shape == truth.shape
        assert res.wall_penetration_mps == 0.0
        assert res.latency_ms >= 0.0
        assert np.all(res.sigma_speed[truth.fluid_mask] > 0.0)
        rep = evaluate_reconstruction(truth, obs, res)
        assert rep.n_eval_points == int(truth.fluid_mask.sum()) - 12
        assert 0.0 <= rep.picp_95 <= 1.0
        reports.append(rep)

    json_p, md_p = write_benchmark_reports(reports, tmp_path / "bench")
    assert json_p.exists() and md_p.exists()


def test_abstains_when_sensors_lost() -> None:
    geom = make_isolated_building()
    truth = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8)
    net = place_sensors(truth, n_sensors=6, strategy="random", seed=1)
    obs = sample_virtual_sensors(truth, net, noise_std_mps=0.1)
    obs_dead = inject_faults(obs, dropout_frac=0.9, seed=2)
    res = IDWReconstructor().reconstruct(truth, obs_dead)
    assert res.validity_flag == ValidityFlag.ABSTAIN


def test_trajectory_exposure_query() -> None:
    geom = make_isolated_building()
    truth = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8)
    net = place_sensors(truth, n_sensors=10, strategy="rooftop_perimeter", geometry=geom, seed=2)
    obs = sample_virtual_sensors(truth, net, noise_std_mps=0.1)
    res = IDWReconstructor().reconstruct(truth, obs)

    ts = np.array([0.0, 1.0, 2.0])
    pos = np.array([[-20.0, 0.0, 12.0], [20.0, 0.0, 12.0], [500.0, 0.0, 12.0]])  # last is out of domain
    vel = np.array([[10.0, 0.0, 0.0], [10.0, 0.0, 0.0], [10.0, 0.0, 0.0]])
    exp = query_trajectory_exposure(truth, res, ts, pos, vel)
    assert exp.hazard_flags[2] == "ABSTAIN"
    assert exp.rel_speed_p95_mps[0] >= exp.rel_speed_mean_mps[0]
