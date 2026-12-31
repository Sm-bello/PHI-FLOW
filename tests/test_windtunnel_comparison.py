"""Tests for experiments/compare_openfoam_windtunnel.py.

These tests exercise pure metric functions and the placeholder data loader;
they do not claim wind-tunnel validation of any CFD result.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from experiments.compare_openfoam_windtunnel import (  # noqa: E402
    H_BUILDING,
    U_REF,
    compare_surface_pressure,
    compare_wake_profiles,
    error_metrics,
    load_aij_placeholder,
)

SCRIPT = PROJECT_ROOT / "experiments" / "compare_openfoam_windtunnel.py"


def test_error_metrics_perfect_prediction() -> None:
    true = np.array([1.0, 2.0, 3.0, 4.0])
    m = error_metrics(true, true.copy(), ref_scale=U_REF)
    assert m["n"] == 4
    assert m["rmse"] == 0.0
    assert m["mae"] == 0.0
    assert m["nrmse"] == 0.0
    assert m["max_abs_error"] == 0.0
    assert m["pearson_r"] == pytest.approx(1.0)


def test_error_metrics_known_offset() -> None:
    true = np.array([1.0, 2.0, 3.0])
    pred = np.array([2.0, 3.0, 4.0])  # constant +1 bias
    m = error_metrics(true, pred, ref_scale=U_REF)
    assert m["n"] == 3
    assert m["rmse"] == pytest.approx(1.0)
    assert m["mae"] == pytest.approx(1.0)
    assert m["max_abs_error"] == pytest.approx(1.0)


def test_error_metrics_empty() -> None:
    true = np.array([float("nan"), float("nan")])
    pred = np.array([1.0, 2.0])
    m = error_metrics(true, pred, ref_scale=U_REF)
    assert m["n"] == 0
    assert np.isnan(m["rmse"])
    assert np.isnan(m["mae"])


def test_placeholder_loader_structure(tmp_path) -> None:
    path = tmp_path / "aij_placeholder.json"
    data = load_aij_placeholder(path)
    assert data["status"] == "synthetic stand-in, not experimental"
    assert "surface_pressure_taps" in data
    assert "wake_profiles" in data
    assert set(data["wake_profiles"].keys()) == {2, 5, 10}
    assert path.exists()  # writer created a concrete file to edit
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["status"] == data["status"]


def test_compare_surface_pressure_all_missing() -> None:
    aij = load_aij_placeholder()
    out = compare_surface_pressure(Path("results/openfoam_isolated_building"), aij)
    assert out["n_missing"] == 4
    assert all(r["Cp_cfd"] is None for r in out["taps"])
    assert all(r["status"] == "missing_cfd_surface_tap" for r in out["taps"])


def test_compare_wake_profiles_no_cfd_data() -> None:
    aij = load_aij_placeholder()
    out = compare_wake_profiles(None, aij)
    assert set(out.keys()) == {"2", "5", "10"}
    for xoh, prof in out.items():
        assert prof["status"] == "no_cfd_wake_data"
        assert prof["metrics"]["n"] == 0
        assert np.isnan(prof["metrics"]["rmse"])


def test_script_runs_end_to_end(tmp_path) -> None:
    """The comparison script must run from a clean checkout and write outputs."""
    completed = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert completed.returncode == 0, completed.stderr
    out_dir = PROJECT_ROOT / "results" / "openfoam_aij_case_a"
    assert (out_dir / "compare_openfoam_aij_metrics.json").exists()
    assert (out_dir / "compare_openfoam_aij_report.md").exists()
    assert (out_dir / "openfoam_vs_aij_case_a.png").exists()


def test_building_constants() -> None:
    assert H_BUILDING == 20.0
    assert U_REF == 8.0
