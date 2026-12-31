#!/usr/bin/env bash
set -euo pipefail
REPO="/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW"
export RUN_ROOT="$HOME/phi_flow_runs/aij_gci_uniform"
export OUT_ROOT="$HOME/phi_flow_runs/aij_gci_uniform_out"
export DIRECTIONS="0"
export BASE_N_XY=28
export BASE_N_Z=14
export WAKE_LEVEL=1
export RUN_TAG="gci_coarse_wl1"
export STL_SRC="$REPO/cfd/cases/aij_isolated_building/constant/triSurface/building.stl"
export GRID_POINTS_PY="$REPO/cfd/cases/aij_multidir/write_cloud_points.py"
mkdir -p "$OUT_ROOT"
bash "$REPO/cfd/cases/aij_multidir/run_multidir.sh"
echo "UNIFORM_COARSE_WL1_DONE"
