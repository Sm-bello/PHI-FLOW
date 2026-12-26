#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
RUN_DIR="${RUN_DIR:-$HOME/phi_flow_runs/abuja_cbd_s1}"
OUT_DIR="$REPO_ROOT/results/abuja_cbd_exp/openfoam_s1_coarse"
mkdir -p "$OUT_DIR"

set +e +u
source /usr/lib/openfoam/openfoam2406/etc/bashrc || true
set -e -u

cd "$RUN_DIR"
# Resume cleanly from checkpoint 120 -> 450 (stage2 already configured)
nice -n 19 simpleFoam > log.simpleFoam.stage2 2>&1
nice -n 19 simpleFoam -postProcess -func yPlus -latestTime > log.yPlus 2>&1 || true
grep -E "patch |y\+" log.yPlus | tail -n 10 || true
echo "TRAILING_BOUNDING=$(tail -n 200 log.simpleFoam.stage2 | grep -c 'bounding' || true)"

python3 "$SCRIPT_DIR/write_cloud_points.py" system/cloudPoints
cat > system/sampleCloud << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object sampleCloud; }
type sets;
libs (sampling);
interpolationScheme cellPoint;
setFormat csv;
fields (U p k);
sets
{
    abuja_enu_3d { type cloud; axis xyz; #include "cloudPoints" }
}
EOF
nice -n 19 postProcess -func sampleCloud -latestTime > log.sample 2>&1
LATEST=$(ls -1 postProcessing/sampleCloud | sort -n | tail -n 1)
cp -f "postProcessing/sampleCloud/$LATEST/"*.csv "$OUT_DIR/"
cp -f log.checkMesh log.simpleFoam.stage1 log.simpleFoam.stage2 log.yPlus log.sample "$OUT_DIR/"
echo "=== [ABUJA S1] RESUMED & COMPLETE -> $OUT_DIR (time=$LATEST) ==="
