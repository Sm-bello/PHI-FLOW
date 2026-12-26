#!/usr/bin/env bash
# Safe, isolated, single-core, low-priority (nice -n 19) OpenFOAM v2406 runner.
# Designed to run alongside existing user simulations without touching any files
# or saturating CPU/RAM.
set -euo pipefail

RUN_DIR="$HOME/phi_flow_runs/aij_isolated_building"
SRC_DIR="/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/cfd/cases/aij_isolated_building"

rm -rf "$RUN_DIR"
mkdir -p "$RUN_DIR"
cp -r "$SRC_DIR/"* "$RUN_DIR/"
cd "$RUN_DIR"
# Ensure Unix LF line endings on all copied OpenFOAM dicts
find . -type f -exec sed -i 's/\r$//' {} +

# Lightweight serial mesh & iteration cap so RAM stays <1 GB and only 1 idle core is used
sed -i 's/endTime         1000;/endTime         500;/' system/controlDict
sed -i 's/writeInterval   200;/writeInterval   250;/' system/controlDict
sed -i 's/level (2 3);/level (1 2);/' system/snappyHexMeshDict
sed -i 's/maxGlobalCells 1800000;/maxGlobalCells 500000;/' system/snappyHexMeshDict
sed -i 's/hex (0 1 2 3 4 5 6 7) (100 50 30)/hex (0 1 2 3 4 5 6 7) (60 32 20)/' system/blockMeshDict

# Source OpenFOAM v2406 cleanly (disable errexit/nounset while sourcing bashrc)
set +e +u
source /usr/lib/openfoam/openfoam2406/etc/bashrc || true
set -e -u

echo "=== [PHI-FLOW] blockMesh (nice -n 19, serial) ==="
nice -n 19 blockMesh > log.blockMesh 2>&1
echo "=== [PHI-FLOW] surfaceFeatureExtract ==="
nice -n 19 surfaceFeatureExtract > log.surfaceFeatureExtract 2>&1
echo "=== [PHI-FLOW] snappyHexMesh ==="
nice -n 19 snappyHexMesh -overwrite > log.snappyHexMesh 2>&1
echo "=== [PHI-FLOW] checkMesh ==="
nice -n 19 checkMesh > log.checkMesh 2>&1
grep -E "cells:|Mesh OK|FAILED" log.checkMesh | head -n 10 || true

echo "=== [PHI-FLOW] simpleFoam (500 iters, nice -n 19, serial) ==="
nice -n 19 simpleFoam > log.simpleFoam 2>&1
echo "=== [PHI-FLOW] simpleFoam tail ==="
tail -n 20 log.simpleFoam

echo "=== [PHI-FLOW] postProcess sampleDict ==="
nice -n 19 postProcess -func sampleDict -latestTime > log.sample 2>&1 || true
OUT_DIR="/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/results/openfoam_isolated_building"
mkdir -p "$OUT_DIR"
cp -f log.checkMesh log.simpleFoam log.sample "$OUT_DIR/" 2>/dev/null || true
if [ -d postProcessing/sampleDict ]; then
    cp -rf postProcessing/sampleDict/* "$OUT_DIR/" 2>/dev/null || true
fi
echo "=== [PHI-FLOW] DONE -> $OUT_DIR ==="
