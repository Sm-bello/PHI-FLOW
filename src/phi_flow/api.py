"""PHI-FLOW v0.3.0 REST API (Contract 6) with stdlib ThreadingHTTPServer.

Serves **precomputed reference fields** (`CFD_RANS` when present, plus
`SYNTHETIC_ANALYTICAL_BASELINE`) and runs **live sparse-sensor reconstruction,
reliability diagrams, 200-seed Monte Carlo histograms, per-point corridor
exposure, and provenance-complete HTML/JSON export**.

NOT live CFD.
"""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import time
from typing import Any
from urllib.parse import parse_qs, urlparse

import numpy as np
from scipy.interpolate import RegularGridInterpolator

from phi_flow import __version__
from phi_flow.contracts import SensorHealth, SensorObservation
from phi_flow.geometry import make_isolated_building
from phi_flow.reconstruction import (
    FaultAwareGappyPODReconstructor,
    GappyPODReconstructor,
    IDWReconstructor,
    RBFReconstructor,
)
from phi_flow.reference import (
    generate_analytical_urban_flow,
    generate_training_snapshot_library,
    load_openfoam_sample_csv,
)
from phi_flow.sensors import inject_typed_faults, place_sensors, sample_virtual_sensors
from phi_flow.validation import (
    compute_reliability_diagram,
    evaluate_reconstruction,
)


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return "unknown"


class PhiFlowService:
    """Stateful research service backing both BENCHMARK and DEPLOYMENT-LIKE modes."""

    def __init__(self) -> None:
        self.git_commit = _git_commit()
        self.sources: dict[str, dict[str, Any]] = {}
        self._load_synthetic_source()
        self._load_cfd_source_if_available()

    def _load_synthetic_source(self) -> None:
        geom = make_isolated_building(20.0, 10.0)
        nx, ny, nz = 23, 23, 12
        train = generate_training_snapshot_library(geom, nx=nx, ny=ny, nz=nz)
        test = generate_analytical_urban_flow(
            geom, nx=nx, ny=ny, nz=nz, u_ref=8.0, wind_dir_deg=0.0, gust_amplitude=1.5, seed=999, case_id="syn_isolated_0deg"
        )
        cal = generate_analytical_urban_flow(
            geom, nx=nx, ny=ny, nz=nz, u_ref=8.5, wind_dir_deg=15.0, gust_amplitude=0.0, seed=555, case_id="syn_isolated_cal15"
        )
        net = place_sensors(test, n_sensors=16, strategy="rooftop_perimeter", geometry=geom, seed=42)
        obs_cal = sample_virtual_sensors(cal, net, noise_std_mps=0.25, seed=99)
        pod_plain = GappyPODReconstructor(n_modes=4, ridge=0.15).fit(train)
        pod_fa = FaultAwareGappyPODReconstructor(n_modes=4, ridge=0.15, innov_thresh=3.2).fit(train)
        pod_fa.calibrate_conformal([cal], [obs_cal], target_coverage=0.95)
        self.sources["SYNTHETIC_ANALYTICAL_BASELINE"] = {
            "label": "SYNTHETIC_ANALYTICAL_BASELINE",
            "geometry": geom,
            "truth": test,
            "cal": cal,
            "train_fields": train,
            "network": net,
            "models": {
                "idw": IDWReconstructor(power=2.0, eps_m=2.0),
                "rbf": RBFReconstructor(smoothing=0.5),
                "gappy_pod": pod_plain,
                "gappy_pod_fault_aware": pod_fa,
            },
            "last_results": {},
        }

    def _load_cfd_source_if_available(self) -> None:
        cfd_root = Path("results/openfoam_multidir/quadrant")
        if not cfd_root.exists():
            return
        geom = make_isolated_building(20.0, 10.0)
        dirs = sorted(
            [int(p.name.split("_")[1]) for p in cfd_root.iterdir() if p.is_dir() and p.name.startswith("dir_") and (p / "enu_grid_3d_k_p_U.csv").exists()]
        )
        if len(dirs) < 4:
            return
        fields = []
        for d in dirs:
            ff = load_openfoam_sample_csv(
                cfd_root / f"dir_{d}" / "enu_grid_3d_k_p_U.csv",
                geometry=geom,
                case_id=f"openfoam_v2406_dir_{d}deg",
                source_type="CFD_RANS",
                boundary_conditions={"wind_dir_deg_toward": d, "u_ref_mps": 8.0, "z_ref_m": 20.0, "z0_m": 0.05, "Ks_m": 0.49, "Cs": 1.0, "turbulence_model": "realizableKE"},
                mesh_info={"cells": 52744, "domain_m": "[-100,100]^2 x [0,100]"},
            )
            fields.append((d, ff))
        # Hold out oblique 45 deg (or middle) as truth, next as calibration, remainder for POD fit
        t_idx = next((i for i, (d, _) in enumerate(fields) if d == 45), len(fields) // 2)
        c_idx = (t_idx + 1) % len(fields)
        test_ff = fields[t_idx][1]
        cal_ff = fields[c_idx][1]
        fit_fields = [ff for i, (_, ff) in enumerate(fields) if i not in (t_idx, c_idx)]
        net = place_sensors(test_ff, n_sensors=16, strategy="rooftop_perimeter", geometry=geom, seed=42)
        obs_cal = sample_virtual_sensors(cal_ff, net, noise_std_mps=0.25, seed=99)
        pod_plain = GappyPODReconstructor(n_modes=min(4, len(fit_fields) - 1), ridge=0.15).fit(fit_fields)
        pod_fa = FaultAwareGappyPODReconstructor(n_modes=min(4, len(fit_fields) - 1), ridge=0.15, innov_thresh=3.2).fit(fit_fields)
        pod_fa.calibrate_conformal([cal_ff], [obs_cal], target_coverage=0.95)
        self.sources["CFD_RANS"] = {
            "label": "CFD_RANS",
            "geometry": geom,
            "truth": test_ff,
            "cal": cal_ff,
            "train_fields": fit_fields,
            "network": net,
            "directions_deg": dirs,
            "models": {
                "idw": IDWReconstructor(power=2.0, eps_m=2.0),
                "rbf": RBFReconstructor(smoothing=0.5),
                "gappy_pod": pod_plain,
                "gappy_pod_fault_aware": pod_fa,
            },
            "last_results": {},
        }

    def list_sources(self) -> dict[str, Any]:
        return {
            "version": __version__,
            "git_commit": self.git_commit,
            "notice": "Precomputed reference + live sparse reconstruction, NOT live CFD.",
            "sources": [
                {
                    "id": k,
                    "label": v["label"],
                    "case_id": v["truth"].provenance.case_id,
                    "shape": list(v["truth"].shape),
                    "z_values": [round(float(z), 2) for z in v["truth"].z],
                    "x_range": [float(v["truth"].x[0]), float(v["truth"].x[-1])],
                    "y_range": [float(v["truth"].y[0]), float(v["truth"].y[-1])],
                    "methods": list(v["models"].keys()),
                }
                for k, v in self.sources.items()
            ],
        }

    def _slice_2d(self, arr: np.ndarray, solid: np.ndarray, slice_mode: str, z_m: float, y_m: float, ff) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        if slice_mode == "xz":
            j = int(np.argmin(np.abs(ff.y - y_m)))
            return arr[:, j, :], solid[:, j, :], ff.x, ff.z
        k = int(np.argmin(np.abs(ff.z - z_m)))
        return arr[:, :, k], solid[:, :, k], ff.x, ff.y

    def reconstruct(self, payload: dict[str, Any]) -> dict[str, Any]:
        src_id = payload.get("source", "CFD_RANS" if "CFD_RANS" in self.sources else "SYNTHETIC_ANALYTICAL_BASELINE")
        if src_id not in self.sources:
            src_id = next(iter(self.sources.keys()))
        ctx = self.sources[src_id]
        ff = ctx["truth"]
        cal = ctx["cal"]
        net = ctx["network"]
        method = payload.get("method", "gappy_pod_fault_aware")
        slice_mode = payload.get("slice_mode", "xy")
        z_m = float(payload.get("z_m", 10.0))
        y_m = float(payload.get("y_m", 0.0))
        noise_std = float(payload.get("noise_std", 0.25))
        fault_type = payload.get("fault_type", "none")
        fault_count = int(payload.get("fault_count", 0))
        fault_mag = float(payload.get("fault_magnitude", 6.0))
        seed = int(payload.get("seed", 42))

        base = sample_virtual_sensors(ff, net, noise_std_mps=noise_std, seed=seed)
        stale = sample_virtual_sensors(cal, net, noise_std_mps=noise_std, seed=seed + 101).values
        obs, subtypes = inject_typed_faults(
            base, fault_type=fault_type, count=fault_count, magnitude=fault_mag, seed=seed + 7, truth_field=ff, last_values=stale
        )

        model = ctx["models"][method]
        # Measure p50/p95 latency over 5 repeated calls (first run + 4 warm runs)
        lat_samples = []
        res = None
        for _ in range(5):
            t0 = time.perf_counter()
            res = model.reconstruct(ff, obs)
            lat_samples.append((time.perf_counter() - t0) * 1e3)
        assert res is not None
        ctx["last_results"][method] = (res, obs, subtypes)

        rep = evaluate_reconstruction(ff, obs, res)
        rel = compute_reliability_diagram(ff, obs, res)

        ref_s, sol_2d, ax1, ax2 = self._slice_2d(ff.speed, ff.solid_mask, slice_mode, z_m, y_m, ff)
        rec_s, _, _, _ = self._slice_2d(res.speed_hat, ff.solid_mask, slice_mode, z_m, y_m, ff)
        ux_ref, _, _, _ = self._slice_2d(ff.u, ff.solid_mask, slice_mode, z_m, y_m, ff)
        vx_or_w, _, _, _ = self._slice_2d(ff.w if slice_mode == "xz" else ff.v, ff.solid_mask, slice_mode, z_m, y_m, ff)
        ux_rec, _, _, _ = self._slice_2d(res.u_hat, ff.solid_mask, slice_mode, z_m, y_m, ff)
        err_3d = np.sqrt((res.u_hat - ff.u) ** 2 + (res.v_hat - ff.v) ** 2 + (res.w_hat - ff.w) ** 2)
        err_2d, _, _, _ = self._slice_2d(err_3d, ff.solid_mask, slice_mode, z_m, y_m, ff)
        sig_2d, _, _, _ = self._slice_2d(res.sigma_speed, ff.solid_mask, slice_mode, z_m, y_m, ff)

        # Build sensor list & diagnostics for all models (even non-FA models)
        diag = res.notes.get("sensor_diagnostics")
        if diag is None:
            diag = []
            for i, sid in enumerate(net.sensor_ids):
                ok = bool(obs.usable_mask[i])
                diag.append(
                    {
                        "id": sid,
                        "reading": [round(float(v), 3) for v in obs.values[i]] if ok else None,
                        "expected": None,
                        "innov_z": None,
                        "flagged": not ok,
                        "reason": "consistent (no innovation gate)" if ok else "missing/dropout (NaN)",
                    }
                )
        sensors_out = []
        for i, sid in enumerate(net.sensor_ids):
            sensors_out.append(
                {
                    "id": sid,
                    "x": float(net.positions_enu[i, 0]),
                    "y": float(net.positions_enu[i, 1]),
                    "z": float(net.positions_enu[i, 2]),
                    "health": obs.health_state[i].value,
                    "true_fault": subtypes[i],
                    **diag[i],
                }
            )

        # Corridor evaluation (over or around building; per-point flags!)
        corridor_type = payload.get("corridor", "over_roof")
        gust_limit = float(payload.get("gust_limit_mps", 12.0))
        downdraft_limit = float(payload.get("downdraft_limit_mps", 2.5))
        n_wp = 17
        xs_c = np.linspace(-40.0, 40.0, n_wp)
        if corridor_type == "lateral_offset":
            ys_c = np.full(n_wp, 24.0)
            zs_c = np.full(n_wp, 14.0)
        elif corridor_type == "through_building_test":
            ys_c = np.zeros(n_wp)
            zs_c = np.full(n_wp, 10.0)
        else:
            ys_c = np.zeros(n_wp)
            zs_c = np.full(n_wp, 28.0)
        pts_c = np.column_stack([xs_c, ys_c, zs_c])
        vel_ac = np.tile(np.array([10.0, 0.0, 0.0]), (n_wp, 1))
        coords = (ff.x, ff.y, ff.z)
        wind_c = np.column_stack(
            [
                RegularGridInterpolator(coords, res.u_hat, bounds_error=False, fill_value=np.nan)(pts_c),
                RegularGridInterpolator(coords, res.v_hat, bounds_error=False, fill_value=np.nan)(pts_c),
                RegularGridInterpolator(coords, res.w_hat, bounds_error=False, fill_value=np.nan)(pts_c),
            ]
        )
        sig_c = np.column_stack(
            [
                RegularGridInterpolator(coords, res.sigma_u, bounds_error=False, fill_value=np.nan)(pts_c),
                RegularGridInterpolator(coords, res.sigma_v, bounds_error=False, fill_value=np.nan)(pts_c),
                RegularGridInterpolator(coords, res.sigma_w, bounds_error=False, fill_value=np.nan)(pts_c),
            ]
        )
        sdf_c = RegularGridInterpolator(coords, ff.sdf, bounds_error=False, fill_value=1.0)(pts_c)
        waypoints = []
        for i in range(n_wp):
            inside = bool(sdf_c[i] <= 0.0)
            if inside:
                waypoints.append({"x": float(xs_c[i]), "y": float(ys_c[i]), "z": float(zs_c[i]), "v_rel": None, "p95": None, "sigma": None, "downdraft": None, "flag": "INSIDE SOLID"})
                continue
            if not np.all(np.isfinite(wind_c[i])):
                waypoints.append({"x": float(xs_c[i]), "y": float(ys_c[i]), "z": float(zs_c[i]), "v_rel": None, "p95": None, "sigma": None, "downdraft": None, "flag": "ABSTAIN"})
                continue
            v_rel = float(np.linalg.norm(vel_ac[i] - wind_c[i]))
            s_mag = float(np.linalg.norm(sig_c[i]))
            p95 = v_rel + 1.6449 * s_mag
            dd = float(max(-wind_c[i, 2], 0.0))
            if p95 > gust_limit or dd > downdraft_limit:
                flag = "CAUTION_EXCEEDANCE"
            elif s_mag > 0.35 * ff.reference_speed:
                flag = "DEGRADED_HIGH_SIGMA"
            else:
                flag = "CLEAR"
            waypoints.append(
                {
                    "x": round(float(xs_c[i]), 2),
                    "y": round(float(ys_c[i]), 2),
                    "z": round(float(zs_c[i]), 2),
                    "v_rel": round(v_rel, 3),
                    "p95": round(p95, 3),
                    "sigma": round(s_mag, 3),
                    "downdraft": round(dd, 3),
                    "flag": flag,
                }
            )

        speed_max = float(max(np.nanmax(ref_s[~sol_2d]), np.nanmax(rec_s[~sol_2d]), 1.0))
        err_sig_max = float(max(np.nanmax(err_2d[~sol_2d]), np.nanmax(sig_2d[~sol_2d]), 0.5))

        return {
            "source_label": ctx["label"],
            "case_id": ff.provenance.case_id,
            "method": method,
            "slice_mode": slice_mode,
            "slice_coord": float(ff.y[int(np.argmin(np.abs(ff.y - y_m)))] if slice_mode == "xz" else ff.z[int(np.argmin(np.abs(ff.z - z_m)))]),
            "axis1": ax1.tolist(),
            "axis2": ax2.tolist(),
            "solid_2d": sol_2d.astype(int).tolist(),
            "ref_speed": np.round(ref_s, 4).tolist(),
            "recon_speed": np.round(rec_s, 4).tolist(),
            "ref_u": np.round(ux_ref, 4).tolist(),
            "ref_v2": np.round(vx_or_w, 4).tolist(),
            "recon_u": np.round(ux_rec, 4).tolist(),
            "err_mag": np.round(err_2d, 4).tolist(),
            "sigma_mag": np.round(sig_2d, 4).tolist(),
            "speed_vmax": round(speed_max, 3),
            "err_sigma_vmax": round(err_sig_max, 3),
            "validity_flag": res.validity_flag.value,
            "validity_reason": res.notes.get("validity_reason", "based on sensor count and distance coverage"),
            "latency_p50_ms": round(float(np.percentile(lat_samples, 50)), 2),
            "latency_p95_ms": round(float(np.percentile(lat_samples, 95)), 2),
            "metrics": {
                "rmse_speed": round(rep.rmse_speed, 4),
                "nrmse_speed": round(rep.nrmse_speed, 4),
                "wake_rmse": round(rep.region_rmse["wake_low_speed_q25"], 4),
                "picp_95": round(rep.picp_95, 4),
                "mpiw_95": round(rep.mpiw_95, 4),
                "div_residual_norm": round(rep.div_residual_norm, 4),
                "wall_penetration_mps": round(rep.wall_penetration_mps, 6),
                "raw_conformal_scale": res.notes.get("raw_conformal_scale"),
            },
            "reliability": rel,
            "sensors": sensors_out,
            "corridor": {
                "type": corridor_type,
                "gust_limit_mps": gust_limit,
                "downdraft_limit_mps": downdraft_limit,
                "hazard_definition": f"CAUTION_EXCEEDANCE when V_rel_p95 = ||V_ac - u_hat|| + 1.645*||sigma|| > {gust_limit} m/s OR downdraft max(-w_hat, 0) > {downdraft_limit} m/s; INSIDE SOLID when SDF <= 0.",
                "waypoints": waypoints,
            },
            "provenance": {
                "software_version": __version__,
                "git_commit": self.git_commit,
                "source_label": ctx["label"],
                "case_provenance": ff.provenance.to_dict(),
                "sensor_strategy": net.placement_strategy,
                "n_sensors": net.n_sensors,
                "noise_std_mps": noise_std,
                "fault_type": fault_type,
                "fault_count": fault_count,
                "fault_magnitude_mps": fault_mag,
                "seed": seed,
            },
        }

    def run_mc_hist(self, payload: dict[str, Any]) -> dict[str, Any]:
        src_id = payload.get("source", "CFD_RANS" if "CFD_RANS" in self.sources else "SYNTHETIC_ANALYTICAL_BASELINE")
        ctx = self.sources[src_id]
        ff = ctx["truth"]
        cal = ctx["cal"]
        geom = ctx["geometry"]
        method = payload.get("method", "gappy_pod_fault_aware")
        fault_type = payload.get("fault_type", "none")
        fault_count = int(payload.get("fault_count", 0))
        fault_mag = float(payload.get("fault_magnitude", 6.0))
        noise_std = float(payload.get("noise_std", 0.25))
        n_mc = min(int(payload.get("n_seeds", 200)), 250)
        model = ctx["models"][method]

        rmses, covs = [], []
        for s in range(n_mc):
            net_s = place_sensors(ff, n_sensors=16, strategy="random", geometry=geom, seed=1000 + s)
            base_s = sample_virtual_sensors(ff, net_s, noise_std_mps=noise_std, seed=2000 + s)
            stale = sample_virtual_sensors(cal, net_s, noise_std_mps=noise_std, seed=3000 + s).values
            obs_s, _ = inject_typed_faults(base_s, fault_type=fault_type, count=fault_count, magnitude=fault_mag, seed=4000 + s, truth_field=ff, last_values=stale)
            rep = evaluate_reconstruction(ff, obs_s, model.reconstruct(ff, obs_s))
            rmses.append(rep.rmse_speed)
            covs.append(rep.picp_95)
        return {
            "source_label": ctx["label"],
            "method": method,
            "n_seeds": n_mc,
            "fault_type": fault_type,
            "rmse_vals": [round(float(x), 4) for x in rmses],
            "picp95_vals": [round(float(x), 4) for x in covs],
            "rmse_mean": round(float(np.mean(rmses)), 4),
            "rmse_p5": round(float(np.percentile(rmses, 5)), 4),
            "rmse_p95": round(float(np.percentile(rmses, 95)), 4),
            "picp95_mean": round(float(np.mean(covs)), 4),
            "picp95_p5": round(float(np.percentile(covs, 5)), 4),
            "picp95_p95": round(float(np.percentile(covs, 95)), 4),
        }


def run_stdlib_server(host: str = "127.0.0.1", port: int = 8088) -> None:
    service = PhiFlowService()
    web_root = Path(__file__).resolve().parents[2] / "web"

    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, code: int, body: dict[str, Any]) -> None:
            raw = json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(raw)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/index.html"):
                html = (web_root / "index.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return
            if parsed.path == "/v1/health":
                self._send_json(200, {"status": "ok", "version": __version__, "git_commit": service.git_commit})
                return
            if parsed.path in ("/v1/sources", "/v1/cases"):
                self._send_json(200, service.list_sources())
                return
            self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length else b"{}"
            payload = json.loads(raw.decode("utf-8"))
            try:
                if self.path == "/v1/reconstruct":
                    self._send_json(200, service.reconstruct(payload))
                elif self.path == "/v1/monte_carlo":
                    self._send_json(200, service.run_mc_hist(payload))
                else:
                    self._send_json(404, {"error": "Not found"})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"PHI-FLOW v{__version__} Digital Twin running at http://{host}:{port}/")
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run PHI-FLOW v0.3.0 API and dashboard.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8088)
    args = parser.parse_args()
    run_stdlib_server(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
