#!/usr/bin/env bash
set -euo pipefail
RUN_DIR="$HOME/phi_flow_runs/aij_isolated_building"
SRC_DIR="/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/cfd/cases/aij_isolated_building"
cp -f "$SRC_DIR/0/U" "$SRC_DIR/0/k" "$SRC_DIR/0/omega" "$SRC_DIR/0/nut" "$RUN_DIR/0/"
find "$RUN_DIR/0" -type f -exec sed -i 's/\r$//' {} +
cd "$RUN_DIR"
set +e +u
source /usr/lib/openfoam/openfoam2406/etc/bashrc || true
set -e -u
echo "=== Running simpleFoam (nice -n 19, serial, 50056 cells) ==="
nice -n 19 simpleFoam > log.simpleFoam 2>&1
echo "=== simpleFoam finished ==="
tail -n 22 log.simpleFoam
nice -n 19 postProcess -func sampleDict -latestTime > log.sample 2>&1 || true
OUT_DIR="/mnt/c/Users/User/Desktop/COMPLETED_PROJECTS/PHI-FLOW/results/openfoam_isolated_building"
mkdir -p "$OUT_DIR"
cp -f log.checkMesh log.simpleFoam log.sample "$OUT_DIR/" 2>/dev/null || true
if [ -d postProcessing/sampleDict ]; then
    cp -rf postProcessing/sampleDict/* "$OUT_DIR/" 2>/dev/null || true
fi
ls -la "$OUT_DIR"
