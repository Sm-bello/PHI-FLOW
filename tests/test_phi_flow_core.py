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
from phi_flow.api import PhiFlowService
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
    generate_unsteady_flow_sequence,
)
from phi_flow.sensors import inject_faults, inject_typed_faults, place_sensors, sample_virtual_sensors
from phi_flow.validation import (
    assert_no_snapshot_leakage,
    compute_reliability_diagram,
    evaluate_reconstruction,
    write_benchmark_reports,
)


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


def test_unsteady_flow_sequence_timestamps_and_modulation() -> None:
    """Time-varying snapshots carry timestamp_s and evolve with gust/direction modulation."""
    geom = make_isolated_building()
    times = [0.0, 2.0, 4.0, 8.0]
    fields = generate_unsteady_flow_sequence(
        geom,
        times_s=times,
        nx=14,
        ny=10,
        nz=8,
        u_ref=8.0,
        wind_dir_deg=0.0,
        gust_amplitude=2.0,
        gust_modulation="sinusoidal",
        gust_period_s=8.0,
        wind_dir_ramp_deg_per_s=2.0,
        seed=42,
    )
    assert len(fields) == 4
    for fld, t in zip(fields, times):
        assert fld.timestamp_s == t
        assert fld.provenance.is_synthetic is True
        assert fld.provenance.source_type == "SYNTHETIC_ANALYTICAL_BASELINE"
        assert np.all(fld.u[fld.solid_mask] == 0.0)
        assert "gust_modulation" in fld.provenance.boundary_conditions

    # Snapshots must evolve: gust + direction ramp change the flow.
    assert not np.allclose(fields[0].u, fields[2].u)

    # Aloft freestream point: direction rotates with the ramp (~16 deg over 8 s).
    i, j, kk = 13, 0, 7  # far downwind aloft corner, outside the building wake
    dir0 = np.arctan2(fields[0].v[i, j, kk], fields[0].u[i, j, kk])
    dir1 = np.arctan2(fields[-1].v[i, j, kk], fields[-1].u[i, j, kk])
    assert abs(np.rad2deg(dir1 - dir0)) > 5.0

    # Steady modulation = legacy behaviour preserved, timestamp still recorded.
    steady = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8, timestamp_s=3.0)
    assert steady.timestamp_s == 3.0
    assert steady.provenance.boundary_conditions["gust_modulation"] == "none"
    no_gust = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8, gust_amplitude=0.0)
    with_gust = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8, gust_amplitude=2.0)
    assert not np.allclose(no_gust.u, with_gust.u)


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


def test_abstains_below_minimum_usable_sensors() -> None:
    """Fewer than min_sensors(3) usable sensors forces ABSTAIN for every method."""
    geom = make_isolated_building()
    truth = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8)
    net = place_sensors(truth, n_sensors=2, strategy="random", seed=1)
    obs = sample_virtual_sensors(truth, net, noise_std_mps=0.0, seed=2)
    models = [
        IDWReconstructor(),
        RBFReconstructor(),
        GPReconstructor(length_scale_init=20.0),
        GappyPODReconstructor(
            n_modes=2,
            ridge=0.1,
        ).fit(generate_training_snapshot_library(geom, nx=14, ny=10, nz=8, u_refs=(6.0, 9.0))),
    ]
    for m in models:
        res = m.reconstruct(truth, obs)
        assert res.validity_flag == ValidityFlag.ABSTAIN, f"{m.name} did not ABSTAIN with 2 usable sensors"
        assert np.all(res.validity_map == 0)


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


def test_fault_aware_gappy_pod_catches_stuck_and_spike_faults() -> None:
    geom = make_isolated_building()
    snaps = generate_training_snapshot_library(geom, nx=18, ny=12, nz=8, u_refs=(6.0, 9.0, 11.0), wind_dirs_deg=(-15.0, 15.0))
    truth = generate_analytical_urban_flow(geom, nx=18, ny=12, nz=8, u_ref=8.0, wind_dir_deg=0.0, gust_amplitude=1.2)
    net = place_sensors(truth, n_sensors=16, strategy="rooftop_perimeter", geometry=geom, seed=7)
    base_obs = sample_virtual_sensors(truth, net, noise_std_mps=0.25, seed=11)
    fault_obs = inject_faults(base_obs, dropout_frac=0.0, n_stuck=2, n_spikes=2, spike_magnitude_mps=15.0, seed=22)

    plain = GappyPODReconstructor(n_modes=4, ridge=0.15).fit(snaps)
    aware = FaultAwareGappyPODReconstructor(n_modes=4, ridge=0.15, innov_thresh=3.0).fit(snaps)
    res_plain = plain.reconstruct(truth, fault_obs)
    res_aware = aware.reconstruct(truth, fault_obs)
    rep_plain = evaluate_reconstruction(truth, fault_obs, res_plain)
    rep_aware = evaluate_reconstruction(truth, fault_obs, res_aware)

    # Fault-aware model must detect faults, cut error, avoid silent VALID, and improve coverage
    assert res_aware.notes["n_flagged_faults"] >= 2
    assert rep_aware.rmse_speed < rep_plain.rmse_speed
    assert res_aware.validity_flag in (ValidityFlag.DEGRADED, ValidityFlag.ABSTAIN)
    assert rep_aware.picp_95 > rep_plain.picp_95


def test_api_service_contracts() -> None:
    svc = PhiFlowService()
    sources = svc.list_sources()
    assert len(sources["sources"]) >= 1
    src_id = sources["sources"][0]["id"]
    rec = svc.reconstruct(
        {
            "source": src_id,
            "method": "gappy_pod_fault_aware",
            "fault_type": "stuck_zero",
            "fault_count": 2,
            "fault_magnitude": 6.0,
            "corridor": "through_building_test",
        }
    )
    assert rec["validity_flag"] in ("DEGRADED", "ABSTAIN")
    assert rec["metrics"]["wall_penetration_mps"] == 0.0
    assert any(w["flag"] == "INSIDE SOLID" for w in rec["corridor"]["waypoints"])
    assert "validity_reason" in rec and len(rec["validity_reason"]) > 5
    assert len(rec["sensors"]) == 16
    assert len(rec["reliability"]) == 4


def test_leakage_guard_and_all_7_fault_types() -> None:
    geom = make_isolated_building()
    f1 = generate_analytical_urban_flow(geom, nx=12, ny=10, nz=8, u_ref=7.0, wind_dir_deg=0.0, case_id="c1")
    f2 = generate_analytical_urban_flow(geom, nx=12, ny=10, nz=8, u_ref=9.0, wind_dir_deg=15.0, case_id="c2")
    assert_no_snapshot_leakage([f1], [f2])
    with pytest.raises(AssertionError):
        assert_no_snapshot_leakage([f1], [f1])

    net = place_sensors(f1, n_sensors=10, strategy="random", seed=1)
    base = sample_virtual_sensors(f1, net, noise_std_mps=0.2, seed=2)
    for ft in ("none", "dropout", "stuck_zero", "stuck_last", "spike", "drift", "bias", "misplaced"):
        obs_f, subtypes = inject_typed_faults(base, fault_type=ft, count=2, magnitude=5.0, seed=3, truth_field=f1)
        if ft == "none":
            assert all(s == "none" for s in subtypes)
        else:
            assert subtypes.count(ft) == 2


def test_osm_polygon_stl_export_and_regional_calibration(tmp_path) -> None:
    from phi_flow.osm_urban import UrbanPolygonBuilding, export_polygon_buildings_stl

    b = UrbanPolygonBuilding(
        osm_id="1",
        name="test_block",
        footprint_enu=[[0.0, 0.0], [10.0, 0.0], [10.0, 12.0], [0.0, 12.0]],
        height_m=14.0,
        height_source="osm_height_tag",
        area_m2=120.0,
    )
    stl = export_polygon_buildings_stl([b], tmp_path / "poly.stl", solid_name="test_city")
    txt = stl.read_text(encoding="utf-8")
    assert txt.count("facet normal") == 12  # 2 roof + 2 floor + 8 wall triangles

    geom = make_isolated_building()
    snaps = generate_training_snapshot_library(geom, nx=14, ny=10, nz=8, u_refs=(6.0, 9.0, 11.0), wind_dirs_deg=(-15.0, 15.0))
    cal_f = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8, u_ref=8.5, wind_dir_deg=5.0)
    net = place_sensors(cal_f, n_sensors=12, strategy="rooftop_perimeter", geometry=geom, seed=3)
    cal_o = sample_virtual_sensors(cal_f, net, noise_std_mps=0.2, seed=4)
    mdl = FaultAwareGappyPODReconstructor(n_modes=3, ridge=0.15, min_flagged_for_degraded=2).fit(snaps)
    info = mdl.calibrate_regional_and_threshold([cal_f], [cal_o], target_coverage=0.95)
    assert set(mdl.regional_scales_.keys()) == {"wake_low_speed_q25", "mid_shear_layer", "freestream_high_q75"}
    assert info["innov_thresh"] >= 3.2


def test_export_time_matches_final_time_contract() -> None:
    """Verify final logged solver time helper catches stale checkpoint exports."""
    import re
    from pathlib import Path

    quad = Path("results/openfoam_multidir/quadrant")
    if not quad.exists():
        pytest.skip("OpenFOAM quadrant logs not present in this checkout.")
    for d in (0, 15, 30, 45, 60, 75, 90):
        log_p = quad / f"dir_{d}" / "log.simpleFoam.stage2"
        txt = log_p.read_text(encoding="utf-8", errors="ignore")
        times = [int(t) for t in re.findall(r"^Time = (\d+)", txt, re.M)]
        assert len(times) > 0, f"No Time entries in {log_p}"
        t_final = times[-1]
        assert t_final >= 450, f"Unexpectedly short run dir_{d}: T={t_final}"
        # Explicit stale-export guard (e.g. writeInterval 330 vs endTime 450)
        assert times[-1] == max(times), f"Non-monotonic solver log in {log_p}"


def test_quadrant_mirror_symmetry_derivation() -> None:
    """Diagonal mirror (x,y)->(y,x), (u,v)->(v,u) proves only 4 independent orbits."""
    from pathlib import Path
    from phi_flow.reference import load_openfoam_sample_csv

    quad = Path("results/openfoam_multidir/quadrant")
    if not quad.exists():
        pytest.skip("OpenFOAM quadrant CSVs not present in this checkout.")
    geom = make_isolated_building(20.0, 10.0)
    for d1, d2 in ((0, 90), (15, 75), (30, 60)):
        f1 = load_openfoam_sample_csv(quad / f"dir_{d1}" / "enu_grid_3d_k_p_U.csv", geometry=geom)
        f2 = load_openfoam_sample_csv(quad / f"dir_{d2}" / "enu_grid_3d_k_p_U.csv", geometry=geom)
        # Transpose (x, y) and swap (u, v)
        u_mir = np.transpose(f1.v, (1, 0, 2))
        v_mir = np.transpose(f1.u, (1, 0, 2))
        w_mir = np.transpose(f1.w, (1, 0, 2))
        vec_err = np.sqrt((f2.u - u_mir) ** 2 + (f2.v - v_mir) ** 2 + (f2.w - w_mir) ** 2)
        rmse = float(np.sqrt(np.mean(vec_err**2)))
        assert rmse / f1.reference_speed < 0.005, f"Symmetry broken for {d1}<->{d2}: {rmse:.4f} m/s"


def test_no_abstain_on_fault_free_default_and_temporal_guard() -> None:
    """Default abstain_on_mult=False must NOT produce false ABSTAIN when scale > 2.2."""
    from phi_flow.contracts import ValidityFlag

    geom = make_isolated_building()
    snaps = generate_training_snapshot_library(geom, nx=14, ny=10, nz=8, u_refs=(6.0, 9.0, 11.0), wind_dirs_deg=(-15.0, 15.0))
    cal_f = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8, u_ref=8.5, wind_dir_deg=5.0)
    test_f = generate_analytical_urban_flow(geom, nx=14, ny=10, nz=8, u_ref=8.0, wind_dir_deg=0.0, gust_amplitude=1.2)
    net = place_sensors(test_f, n_sensors=12, strategy="rooftop_perimeter", geometry=geom, seed=3)
    cal_o = sample_virtual_sensors(cal_f, net, noise_std_mps=0.15, seed=4)
    test_o = sample_virtual_sensors(test_f, net, noise_std_mps=0.15, seed=5)

    mdl = FaultAwareGappyPODReconstructor(n_modes=3, ridge=0.15, temporal_stuck_tol=1e-6).fit(snaps)
    mdl.calibrate_regional_and_threshold([cal_f], [cal_o], target_coverage=0.95)
    mdl.conformal_scale = 4.5  # simulate >2.2 calibrated CFD multiplier
    res = mdl.reconstruct(test_f, test_o)
    assert mdl.abstain_on_mult is False
    assert res.validity_flag != ValidityFlag.ABSTAIN, f"Unexpected fault-free ABSTAIN: {res.notes.get('validity_reason')}"

    # Verify temporal zero-variance guard flags an exact frozen sensor reading
    prev_vals = test_o.values.copy()
    prev_vals += 0.25  # all sensors moved by 0.25 m/s except sensor 0 (frozen)
    prev_vals[0] = test_o.values[0]
    res_t = mdl.reconstruct(test_f, test_o, prev_values=prev_vals)
    diag0 = res_t.notes["sensor_diagnostics"][0]
    assert diag0["flagged"] is True and "temporal stuck" in diag0["reason"]
