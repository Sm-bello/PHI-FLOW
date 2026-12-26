#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${PHI_FLOW_ROOT:-$(cd "$SCRIPT_DIR/../../.." && pwd)}"
RUN_ROOT="${RUN_ROOT:-$HOME/phi_flow_runs/aij_multidir}"
MESH_DIR="${MESH_DIR:-$RUN_ROOT/mesh_test0}"
OUT_ROOT="${OUT_ROOT:-$REPO_ROOT/results/openfoam_multidir/quadrant}"
FOAM_BASHRC="${FOAM_BASHRC:-/usr/lib/openfoam/openfoam2406/etc/bashrc}"
case "$RUN_ROOT" in
    ""|"/"|"$HOME") echo "Refusing unsafe RUN_ROOT='$RUN_ROOT'"; exit 1 ;;
esac
mkdir -p "$OUT_ROOT"

set +e +u
source "$FOAM_BASHRC" || true
set -e -u

# First, properly compute y+ on existing dir_test0_0 using simpleFoam -postProcess
echo "=== Verifying dir_0 real y+ ==="
cd "$RUN_ROOT/dir_test0_0"
nice -n 19 simpleFoam -postProcess -func yPlus -latestTime > log.yPlus.real 2>&1 || true
grep -E "patch |y\+" log.yPlus.real | tail -n 10 || true
mkdir -p "$OUT_ROOT/dir_0"
cp -f postProcessing/sampleCloud/*/*.csv "$OUT_ROOT/dir_0/"
cp -f log.simpleFoam.stage2 log.yPlus.real "$OUT_ROOT/dir_0/"
cp -f "$MESH_DIR/log.checkMesh" "$OUT_ROOT/log.checkMesh"

# Also check wake centerline min U_x and recirculation length for dir_0
python3 -c "
import csv
with open('$OUT_ROOT/dir_0/wake_centerline_z10_k_p_U.csv') as f:
    rows = list(csv.DictReader(f))
post = [(float(r['x']), float(r['U_0'])) for r in rows if float(r['x']) > 5.0]
min_x, min_u = min(post, key=lambda t: t[1])
reatt = [x for x, u in post if u >= 0.0]
print(f'dir_0 wake: min U_x={min_u:.3f} m/s at x={min_x:.1f} m; reattach x~={reatt[0] if reatt else None} m')
"

# Copy directions 15 30 45 60 75 90 reusing the exact same verified mesh_test0
for DEG in ${DIRECTIONS:-15 30 45 60 75 90}; do
    CASE_DIR="$RUN_ROOT/dir_quad_${DEG}"
    rm -rf "$CASE_DIR"
    cp -r "$MESH_DIR" "$CASE_DIR"
    cd "$CASE_DIR"

    read -r EX EY U_INIT_X U_INIT_Y BC_WEST BC_EAST BC_SOUTH BC_NORTH < <(python3 -c "
import math
th = math.radians(float($DEG))
ex, ey = math.cos(th), math.sin(th)
def side(nx, ny):
    return 'inlet' if (nx*ex + ny*ey) < -1e-6 else 'outlet'
print(f'{ex:.8f} {ey:.8f} {8.0*ex:.4f} {8.0*ey:.4f} {side(-1,0)} {side(1,0)} {side(0,-1)} {side(0,1)}')
")

    write_u_patch() {
        if [ "$2" = "inlet" ]; then
            printf "    %s { type atmBoundaryLayerInletVelocity; flowDir (%s %s 0); zDir (0 0 1); Uref 8.0; Zref 20.0; z0 uniform 0.05; d uniform 0.0; zGround uniform 0.0; value \$internalField; }\n" "$1" "$EX" "$EY"
        else
            printf "    %s { type inletOutlet; inletValue uniform (0 0 0); value \$internalField; }\n" "$1"
        fi
    }
    write_k_patch() {
        if [ "$2" = "inlet" ]; then
            printf "    %s { type atmBoundaryLayerInletK; flowDir (%s %s 0); zDir (0 0 1); Uref 8.0; Zref 20.0; z0 uniform 0.05; d uniform 0.0; zGround uniform 0.0; value \$internalField; }\n" "$1" "$EX" "$EY"
        else
            printf "    %s { type inletOutlet; inletValue \$internalField; value \$internalField; }\n" "$1"
        fi
    }
    write_e_patch() {
        if [ "$2" = "inlet" ]; then
            printf "    %s { type atmBoundaryLayerInletEpsilon; flowDir (%s %s 0); zDir (0 0 1); Uref 8.0; Zref 20.0; z0 uniform 0.05; d uniform 0.0; zGround uniform 0.0; value \$internalField; }\n" "$1" "$EX" "$EY"
        else
            printf "    %s { type inletOutlet; inletValue \$internalField; value \$internalField; }\n" "$1"
        fi
    }
    write_p_patch() {
        if [ "$2" = "inlet" ]; then
            printf "    %s { type zeroGradient; }\n" "$1"
        else
            printf "    %s { type fixedValue; value uniform 0; }\n" "$1"
        fi
    }

    {
        echo 'FoamFile { version 2.0; format ascii; class volVectorField; object U; }'
        echo 'dimensions [0 1 -1 0 0 0 0];'
        echo "internalField uniform ($U_INIT_X $U_INIT_Y 0);"
        echo 'boundaryField {'
        write_u_patch west "$BC_WEST"; write_u_patch east "$BC_EAST"; write_u_patch south "$BC_SOUTH"; write_u_patch north "$BC_NORTH"
        echo '    top { type symmetryPlane; } ground { type noSlip; } building { type noSlip; }'
        echo '}'
    } > 0/U
    {
        echo 'FoamFile { version 2.0; format ascii; class volScalarField; object p; }'
        echo 'dimensions [0 2 -2 0 0 0 0];'
        echo 'internalField uniform 0;'
        echo 'boundaryField {'
        write_p_patch west "$BC_WEST"; write_p_patch east "$BC_EAST"; write_p_patch south "$BC_SOUTH"; write_p_patch north "$BC_NORTH"
        echo '    top { type symmetryPlane; } ground { type zeroGradient; } building { type zeroGradient; }'
        echo '}'
    } > 0/p
    {
        echo 'FoamFile { version 2.0; format ascii; class volScalarField; object k; }'
        echo 'dimensions [0 2 -2 0 0 0 0];'
        echo 'internalField uniform 1.0;'
        echo 'boundaryField {'
        write_k_patch west "$BC_WEST"; write_k_patch east "$BC_EAST"; write_k_patch south "$BC_SOUTH"; write_k_patch north "$BC_NORTH"
        echo '    top { type symmetryPlane; } ground { type kqRWallFunction; value $internalField; } building { type kqRWallFunction; value $internalField; }'
        echo '}'
    } > 0/k
    {
        echo 'FoamFile { version 2.0; format ascii; class volScalarField; object epsilon; }'
        echo 'dimensions [0 2 -3 0 0 0 0];'
        echo 'internalField uniform 0.02;'
        echo 'boundaryField {'
        write_e_patch west "$BC_WEST"; write_e_patch east "$BC_EAST"; write_e_patch south "$BC_SOUTH"; write_e_patch north "$BC_NORTH"
        echo '    top { type symmetryPlane; } ground { type epsilonWallFunction; value $internalField; } building { type epsilonWallFunction; value $internalField; }'
        echo '}'
    } > 0/epsilon
    cat > 0/nut << 'EOF'
FoamFile { version 2.0; format ascii; class volScalarField; object nut; }
dimensions [0 2 -1 0 0 0 0];
internalField uniform 0;
boundaryField {
    west { type calculated; value uniform 0; }
    east { type calculated; value uniform 0; }
    south { type calculated; value uniform 0; }
    north { type calculated; value uniform 0; }
    top { type symmetryPlane; }
    ground { type nutkRoughWallFunction; Ks uniform 0.49; Cs uniform 1.0; value uniform 0; }
    building { type nutkWallFunction; value uniform 0; }
}
EOF

    echo "=== [quadrant] dir=${DEG}deg stage1 (upwind, 100 iters) ==="
    sed -i 's/endTime         120;/endTime         100;/' system/controlDict
    sed -i 's/writeInterval   120;/writeInterval   100;/' system/controlDict
    nice -n 19 simpleFoam > log.simpleFoam.stage1 2>&1

    echo "=== [quadrant] dir=${DEG}deg stage2 (linearUpwind, ->450) ==="
    sed -i 's/endTime         100;/endTime         450;/' system/controlDict
    sed -i 's/startFrom       startTime;/startFrom       latestTime;/' system/controlDict
    sed -i 's/writeInterval   100;/writeInterval   350;/' system/controlDict
    sed -i 's/div(phi,U)                      bounded Gauss upwind;/div(phi,U)                      bounded Gauss linearUpwind grad(U);/' system/fvSchemes
    nice -n 19 simpleFoam > log.simpleFoam.stage2 2>&1

    nice -n 19 simpleFoam -postProcess -func yPlus -latestTime > log.yPlus.real 2>&1 || true
    BOUND_TAIL=$(tail -n 200 log.simpleFoam.stage2 | grep -c "bounding" || true)
    cat > system/sampleCloud << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object sampleCloud; }
type            sets;
libs            (sampling);
interpolationScheme cellPoint;
setFormat       csv;
fields          (U p k);
sets
{
    enu_grid_3d { type cloud; axis xyz; #include "cloudPoints" }
    wake_centerline_z10 { type uniform; axis x; start (-45 0 10); end (45 0 10); nPoints 46; }
    leeward_vertical_x20 { type uniform; axis z; start (20 0 1); end (20 0 45); nPoints 45; }
}
EOF
    nice -n 19 postProcess -func sampleCloud -latestTime > log.sample 2>&1
    LATEST_TIME=$(ls -1 postProcessing/sampleCloud | sort -n | tail -n 1)
    DEST="$OUT_ROOT/dir_${DEG}"
    mkdir -p "$DEST"
    cp -f "postProcessing/sampleCloud/$LATEST_TIME/"*.csv "$DEST/"
    cp -f log.simpleFoam.stage2 log.yPlus.real "$DEST/"
    echo "dir=${DEG}deg DONE | time=$LATEST_TIME | trailing_bounding=$BOUND_TAIL"
done
echo "=== ALL QUADRANT DIRECTIONS COMPLETE ==="
