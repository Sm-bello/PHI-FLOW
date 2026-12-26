"""PHI-FLOW REST API (Contract 6) with zero-dependency stdlib server fallback.

IMPORTANT HONESTY CONTRACT:
This server serves **precomputed reference fields** and executes **live sparse-sensor
reconstruction + uncertainty quantification** interactively. It does NOT run live CFD.

Usage:
    PYTHONPATH=src python -m phi_flow.api --port 8088
Then open http://127.0.0.1:8088/ in your browser.
"""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import numpy as np

from phi_flow.contracts import SensorHealth, SensorObservation
from phi_flow.exposure import query_trajectory_exposure
from phi_flow.geometry import make_isolated_building, make_urban_canyon
from phi_flow.reconstruction import (
    FaultAwareGappyPODReconstructor,
    GappyPODReconstructor,
    IDWReconstructor,
    RBFReconstructor,
)
from phi_flow.reference import generate_analytical_urban_flow, generate_training_snapshot_library
from phi_flow.sensors import place_sensors, sample_virtual_sensors
from phi_flow.validation import evaluate_reconstruction


class PhiFlowService:
    """Stateful in-memory research service implementing Contract 6 endpoints."""

    def __init__(self) -> None:
        self.cases: dict[str, dict[str, Any]] = {}
        self._register_canonical_case("aij_isolated", make_isolated_building(20.0, 10.0), gust=1.5)
        self._register_canonical_case("urban_canyon_hw1", make_urban_canyon(20.0, 10.0, 20.0), gust=1.2)

    def _register_canonical_case(self, case_id: str, geom, gust: float = 1.5) -> None:
        nx, ny, nz = 28, 18, 12
        train_snaps = generate_training_snapshot_library(geom, nx=nx, ny=ny, nz=nz)
        truth = generate_analytical_urban_flow(
            geom,
            nx=nx,
            ny=ny,
            nz=nz,
            u_ref=8.0,
            wind_dir_deg=0.0,
            gust_amplitude=gust,
            seed=999,
            case_id=case_id,
        )
        net = place_sensors(truth, n_sensors=16, strategy="rooftop_perimeter", geometry=geom, seed=7)
        obs = sample_virtual_sensors(truth, net, noise_std_mps=0.25, seed=11)

        pod_plain = GappyPODReconstructor(n_modes=6, ridge=0.15).fit(train_snaps)
        pod_fault = FaultAwareGappyPODReconstructor(n_modes=6, ridge=0.15).fit(train_snaps)
        # Split-conformal calibration on held-out noisy snapshots (subset)
        cal_fields = train_snaps[::4]
        cal_obs = [sample_virtual_sensors(f, net, noise_std_mps=0.25, seed=50 + i) for i, f in enumerate(cal_fields)]
        pod_fault.calibrate_conformal(cal_fields, cal_obs, target_coverage=0.95)

        self.cases[case_id] = {
            "geometry": geom,
            "truth": truth,
            "network": net,
            "base_obs": obs,
            "models": {
                "idw": IDWReconstructor(power=2.0, eps_m=2.0),
                "rbf": RBFReconstructor(smoothing=0.5),
                "gappy_pod": pod_plain,
                "gappy_pod_fault_aware": pod_fault,
            },
            "last_results": {},
        }

    def list_cases(self) -> dict[str, Any]:
        items = []
        for cid, ctx in self.cases.items():
            ff = ctx["truth"]
            items.append(
                {
                    "case_id": cid,
                    "geometry_name": ctx["geometry"].name,
                    "source_type": ff.provenance.source_type,
                    "is_synthetic": ff.provenance.is_synthetic,
                    "shape": list(ff.shape),
                    "frame": ff.frame.to_dict(),
                    "n_sensors": ctx["network"].n_sensors,
                    "available_methods": list(ctx["models"].keys()),
                }
            )
        return {
            "notice": "Precomputed reference fields + interactive sparse reconstruction (NOT live CFD).",
            "cases": items,
        }

    def get_case_slice(self, case_id: str, z_m: float = 10.0) -> dict[str, Any]:
        ctx = self.cases[case_id]
        ff = ctx["truth"]
        k = int(np.argmin(np.abs(ff.z - z_m)))
        net = ctx["network"]
        sensors = [
            {
                "id": sid,
                "x": float(pos[0]),
                "y": float(pos[1]),
                "z": float(pos[2]),
                "type": stype,
                "base_val": [float(v) for v in ctx["base_obs"].values[i]],
            }
            for i, (sid, pos, stype) in enumerate(zip(net.sensor_ids, net.positions_enu, net.sensor_types))
        ]
        return {
            "case_id": case_id,
            "source_type": ff.provenance.source_type,
            "slice_z_m": float(ff.z[k]),
            "x": ff.x.tolist(),
            "y": ff.y.tolist(),
            "solid_mask": ff.solid_mask[:, :, k].astype(int).tolist(),
            "ref_speed": np.round(ff.speed[:, :, k], 4).tolist(),
            "ref_u": np.round(ff.u[:, :, k], 4).tolist(),
            "ref_v": np.round(ff.v[:, :, k], 4).tolist(),
            "frame": ff.frame.to_dict(),
            "sensors": sensors,
        }

    def reconstruct(self, payload: dict[str, Any]) -> dict[str, Any]:
        case_id = payload.get("case_id", "aij_isolated")
        method = payload.get("method", "gappy_pod_fault_aware")
        z_m = float(payload.get("slice_z_m", 10.0))
        fault_map: dict[str, str] = payload.get("sensor_faults", {})

        ctx = self.cases[case_id]
        ff = ctx["truth"]
        base: SensorObservation = ctx["base_obs"]
        net = ctx["network"]

        vals = base.values.copy()
        health = list(base.health_state)
        for i, sid in enumerate(net.sensor_ids):
            mode = fault_map.get(sid, "OK").upper()
            if mode == "DROPOUT":
                vals[i, :] = np.nan
                health[i] = SensorHealth.DROPOUT
            elif mode == "STUCK":
                vals[i, :] = np.array([0.0, 0.0, 0.0])
                health[i] = SensorHealth.STUCK
            elif mode == "SPIKE":
                vals[i, :] = vals[i, :] + np.array([15.0, -10.0, 8.0])
                health[i] = SensorHealth.SPIKE
            else:
                health[i] = SensorHealth.OK

        fault_label = "interactive_faults" if any(h != SensorHealth.OK for h in health) else "noisy"
        obs = SensorObservation(
            network=net,
            values=vals,
            noise_std=base.noise_std,
            health_state=health,
            is_synthetic=True,
            noise_model=base.noise_model,
            fault_scenario=fault_label,
        )
        model = ctx["models"][method]
        res = model.reconstruct(ff, obs)
        ctx["last_results"][method] = res
        rep = evaluate_reconstruction(ff, obs, res)

        k = int(np.argmin(np.abs(ff.z - z_m)))
        vec_err = np.sqrt(
            (res.u_hat[:, :, k] - ff.u[:, :, k]) ** 2
            + (res.v_hat[:, :, k] - ff.v[:, :, k]) ** 2
            + (res.w_hat[:, :, k] - ff.w[:, :, k]) ** 2
        )
        return {
            "case_id": case_id,
            "method": method,
            "slice_z_m": float(ff.z[k]),
            "validity_flag": res.validity_flag.value,
            "latency_ms": round(res.latency_ms, 3),
            "n_sensors_used": res.n_sensors_used,
            "notes": res.notes,
            "metrics": {
                "rmse_speed": round(rep.rmse_speed, 4),
                "nrmse_speed": round(rep.nrmse_speed, 4),
                "wake_rmse": round(rep.region_rmse.get("wake_low_speed_q25", 0.0), 4),
                "div_residual_norm": round(rep.div_residual_norm, 4),
                "wall_penetration_mps": round(rep.wall_penetration_mps, 6),
                "picp_95": round(rep.picp_95, 4),
                "gaussian_nll": round(rep.gaussian_nll, 4),
            },
            "recon_speed": np.round(res.speed_hat[:, :, k], 4).tolist(),
            "error_mag": np.round(vec_err, 4).tolist(),
            "sigma_speed": np.round(res.sigma_speed[:, :, k], 4).tolist(),
            "validity_map": res.validity_map[:, :, k].astype(int).tolist(),
            "sensor_health": {sid: h.value for sid, h in zip(net.sensor_ids, health)},
        }

    def trajectory_exposure(self, payload: dict[str, Any]) -> dict[str, Any]:
        case_id = payload.get("case_id", "aij_isolated")
        method = payload.get("method", "gappy_pod_fault_aware")
        gust_limit = float(payload.get("gust_limit_mps", 12.0))
        ctx = self.cases[case_id]
        ff = ctx["truth"]
        res = ctx["last_results"].get(method)
        if res is None:
            self.reconstruct({"case_id": case_id, "method": method})
            res = ctx["last_results"][method]

        n_wp = 15
        ts = np.linspace(0.0, 14.0, n_wp)
        pos = np.column_stack([np.linspace(-30.0, 75.0, n_wp), np.zeros(n_wp), np.full(n_wp, 14.0)])
        vel = np.tile(np.array([14.0, 0.0, 0.0]), (n_wp, 1))
        exp = query_trajectory_exposure(ff, res, ts, pos, vel, gust_limit_mps=gust_limit)
        return {
            "case_id": case_id,
            "method": method,
            "gust_limit_mps": gust_limit,
            "waypoints": [
                {
                    "t_s": round(float(exp.timestamps_s[i]), 2),
                    "x": round(float(exp.positions_enu[i, 0]), 2),
                    "y": round(float(exp.positions_enu[i, 1]), 2),
                    "z": round(float(exp.positions_enu[i, 2]), 2),
                    "rel_speed_mean": round(float(exp.rel_speed_mean_mps[i]), 3)
                    if np.isfinite(exp.rel_speed_mean_mps[i])
                    else None,
                    "rel_speed_p95": round(float(exp.rel_speed_p95_mps[i]), 3)
                    if np.isfinite(exp.rel_speed_p95_mps[i])
                    else None,
                    "downdraft_mps": round(float(exp.downdraft_mps[i]), 3)
                    if np.isfinite(exp.downdraft_mps[i])
                    else None,
                    "flag": exp.hazard_flags[i],
                }
                for i in range(n_wp)
            ],
        }


def run_stdlib_server(host: str = "127.0.0.1", port: int = 8088) -> None:
    """Serve the API and static digital-twin viewer using Python's stdlib HTTP server."""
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
                self._send_json(200, {"status": "ok", "service": "phi-flow-api", "version": "0.2.0"})
                return
            if parsed.path == "/v1/cases":
                self._send_json(200, service.list_cases())
                return
            if parsed.path.startswith("/v1/cases/") and parsed.path.endswith("/field"):
                case_id = parsed.path.split("/")[3]
                qs = parse_qs(parsed.query)
                z_m = float(qs.get("z_m", ["10.0"])[0])
                try:
                    self._send_json(200, service.get_case_slice(case_id, z_m=z_m))
                except KeyError:
                    self._send_json(404, {"error": f"Unknown case_id: {case_id}"})
                return
            self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length else b"{}"
            payload = json.loads(raw.decode("utf-8"))
            try:
                if self.path == "/v1/reconstruct":
                    self._send_json(200, service.reconstruct(payload))
                elif self.path == "/v1/exposure/trajectory":
                    self._send_json(200, service.trajectory_exposure(payload))
                else:
                    self._send_json(404, {"error": "Not found"})
            except Exception as exc:  # pragma: no cover
                self._send_json(400, {"error": str(exc)})

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"PHI-FLOW API & Digital Twin running at http://{host}:{port}/")
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run PHI-FLOW API and interactive digital twin.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8088)
    args = parser.parse_args()
    run_stdlib_server(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
