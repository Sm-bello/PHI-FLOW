#!/usr/bin/env bash
# Phase 4.15: 3-mesh grid sensitivity (coarse / medium / fine) at 0 deg,
# serial, nice -n 19, strictly isolated in ~/phi_flow_runs/aij_multidir.
set -euo pipefail
SCRIPT="/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/cfd/cases/aij_multidir/run_multidir.sh"

echo "=== [GCI 1/3] COARSE (28x28x14, wake_level=0) ==="
DIRECTIONS="0" BASE_N_XY=28 BASE_N_Z=14 WAKE_LEVEL=0 RUN_TAG=gci_coarse bash "$SCRIPT"

echo "=== [GCI 2/3] MEDIUM (36x36x18, wake_level=1) — reuse quadrant/dir_0 if present ==="
if [ -f "/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/results/openfoam_multidir/quadrant/dir_0/wake_centerline_z10_k_p_U.csv" ]; then
    mkdir -p "/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/results/openfoam_multidir/gci_medium/dir_0"
    cp -f "/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/results/openfoam_multidir/quadrant/dir_0/"* "/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/results/openfoam_multidir/gci_medium/dir_0/"
    cp -f "/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/results/openfoam_multidir/quadrant/log.checkMesh" "/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/results/openfoam_multidir/gci_medium/log.checkMesh"
else
    DIRECTIONS="0" BASE_N_XY=36 BASE_N_Z=18 WAKE_LEVEL=1 RUN_TAG=gci_medium bash "$SCRIPT"
fi

echo "=== [GCI 3/3] FINE (44x44x22, wake_level=1) ==="
DIRECTIONS="0" BASE_N_XY=44 BASE_N_Z=22 WAKE_LEVEL=1 RUN_TAG=gci_fine bash "$SCRIPT"

echo "=== [GCI] ALL 3 MESHES COMPLETE ==="
