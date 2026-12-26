#!/usr/bin/env bash
# Phase 1 + Phase 4 safe multi-direction OpenFOAM v2406 runner.
# Runs STRICTLY serial at nice -n 19 in ~/phi_flow_runs/aij_multidir so it never
# interferes with active reactingFoam jobs.
#
# Key physics fixes vs v0.2.0:
#   1. Symmetric square domain [-100,100]^2 x [0,100] m (5H all sides) with
#      per-face dynamic inlet/outlet BCs so oblique wind angles never hit blocking
#      symmetry walls.
#   2. Ground roughness satisfies Blocken et al. (2007) Ks <= z_p:
#      z0 = 0.05 m, Cs = 1.0 -> Ks = 0.49 m (strictly < first cell center z_p).
#   3. realizableKE + consistent Richards-Hoxey atmBoundaryLayerInletK/Epsilon
#      (loaded via libatmosphericModels.so) to eliminate kOmegaSST corner k-blowup.
#   4. Two-stage discretization: 1st-order bounded warmup (120 iters) -> 2nd-order
#      linearUpwind to convergence.
#   5. Exports full 3D ENU regular-grid velocity, p, k via OpenFOAM cloud sampling
#      plus yPlus stats and bounding-message audit.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${PHI_FLOW_ROOT:-$(cd "$SCRIPT_DIR/../../.." && pwd)}"
RUN_ROOT="${RUN_ROOT:-$HOME/phi_flow_runs/aij_multidir}"
OUT_ROOT="${OUT_ROOT:-$REPO_ROOT/results/openfoam_multidir}"
STL_SRC="${STL_SRC:-$REPO_ROOT/cfd/cases/aij_isolated_building/constant/triSurface/building.stl}"
GRID_POINTS_PY="${GRID_POINTS_PY:-$SCRIPT_DIR/write_cloud_points.py}"
FOAM_BASHRC="${FOAM_BASHRC:-/usr/lib/openfoam/openfoam2406/etc/bashrc}"

# Guard against destructive rm -rf on empty/root RUN_ROOT
case "$RUN_ROOT" in
    ""|"/"|"$HOME") echo "Refusing unsafe RUN_ROOT='$RUN_ROOT'"; exit 1 ;;
esac

DIRECTIONS="${DIRECTIONS:-0 30 60 90 120 150 180 210 240 270 300 330}"
BASE_N_XY="${BASE_N_XY:-40}"
BASE_N_Z="${BASE_N_Z:-20}"
WAKE_LEVEL="${WAKE_LEVEL:-1}"
RUN_TAG="${RUN_TAG:-medium}"

set +e +u
source "$FOAM_BASHRC" || true
set -e -u

mkdir -p "$RUN_ROOT" "$OUT_ROOT/$RUN_TAG"

# ---------- Build shared symmetric mesh ONCE ----------
MESH_DIR="$RUN_ROOT/mesh_${RUN_TAG}"
rm -rf "$MESH_DIR"
mkdir -p "$MESH_DIR/0" "$MESH_DIR/constant/triSurface" "$MESH_DIR/system"
cp -f "$STL_SRC" "$MESH_DIR/constant/triSurface/building.stl"

cat > "$MESH_DIR/system/controlDict" << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object controlDict; }
application     simpleFoam;
libs            ("libatmosphericModels.so");
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         120;
deltaT          1;
writeControl    timeStep;
writeInterval   120;
purgeWrite      2;
writeFormat     ascii;
writePrecision  6;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable true;
EOF

cat > "$MESH_DIR/system/blockMeshDict" << EOF
FoamFile { version 2.0; format ascii; class dictionary; object blockMeshDict; }
scale 1;
vertices
(
    (-100 -100   0)
    ( 100 -100   0)
    ( 100  100   0)
    (-100  100   0)
    (-100 -100 100)
    ( 100 -100 100)
    ( 100  100 100)
    (-100  100 100)
);
blocks
(
    hex (0 1 2 3 4 5 6 7) ($BASE_N_XY $BASE_N_XY $BASE_N_Z) simpleGrading (1 1 2.0)
);
edges ();
boundary
(
    west   { type patch; faces ((0 4 7 3)); }
    east   { type patch; faces ((2 6 5 1)); }
    south  { type patch; faces ((0 1 5 4)); }
    north  { type patch; faces ((3 7 6 2)); }
    top    { type symmetryPlane; faces ((4 5 6 7)); }
    ground { type wall; faces ((0 3 2 1)); }
);
EOF

cat > "$MESH_DIR/system/surfaceFeatureExtractDict" << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object surfaceFeatureExtractDict; }
building.stl
{
    extractionMethod extractFromSurface;
    extractFromSurfaceCoeffs { includedAngle 150; }
    writeObj yes;
}
EOF

cat > "$MESH_DIR/system/snappyHexMeshDict" << EOF
FoamFile { version 2.0; format ascii; class dictionary; object snappyHexMeshDict; }
castellatedMesh true;
snap            true;
addLayers       false;
geometry
{
    building.stl { type triSurfaceMesh; name building; }
    wakeBox { type searchableBox; min (-55 -55 0); max (55 55 48); }
};
castellatedMeshControls
{
    maxLocalCells 500000;
    maxGlobalCells 600000;
    minRefinementCells 10;
    maxLoadUnbalance 0.10;
    nCellsBetweenLevels 2;
    features ();
    refinementSurfaces
    {
        building { level (2 2); patchInfo { type wall; } }
    }
    resolveFeatureAngle 30;
    refinementRegions
    {
        wakeBox { mode inside; levels ((1E15 $WAKE_LEVEL)); }
    }
    locationInMesh (-51.3 2.1 51.7);
    allowFreeStandingZoneFaces true;
}
snapControls
{
    nSmoothPatch 3;
    tolerance 2.0;
    nSolveIter 30;
    nRelaxIter 5;
    nFeatureSnapIter 8;
    implicitFeatureSnap true;
    explicitFeatureSnap false;
    multiRegionFeatureSnap false;
}
addLayersControls
{
    relativeSizes true;
    layers {}
    expansionRatio 1.2;
    finalLayerThickness 0.3;
    minThickness 0.1;
    nGrow 0;
    featureAngle 60;
    nRelaxIter 3;
    nSmoothSurfaceNormals 1;
    nSmoothNormals 3;
    nSmoothThickness 10;
    maxFaceThicknessRatio 0.5;
    maxThicknessToMedialRatio 0.3;
    minMedianAxisAngle 90;
    nBufferCellsNoExtrude 0;
    nLayerIter 50;
}
meshQualityControls
{
    maxNonOrtho 65;
    maxBoundarySkewness 20;
    maxInternalSkewness 4;
    maxConcave 80;
    minVol 1e-13;
    minTetQuality 1e-15;
    minArea -1;
    minTwist 0.02;
    minDeterminant 0.001;
    minFaceWeight 0.02;
    minVolRatio 0.01;
    minTriangleTwist -1;
    nSmoothScale 4;
    errorReduction 0.75;
}
mergeTolerance 1e-6;
EOF

cat > "$MESH_DIR/system/fvSchemes" << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object fvSchemes; }
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; grad(U) cellLimited Gauss linear 1; }
divSchemes
{
    default                         none;
    div(phi,U)                      bounded Gauss upwind;
    div(phi,k)                      bounded Gauss upwind;
    div(phi,epsilon)                bounded Gauss upwind;
    div((nuEff*dev2(T(grad(U)))))   Gauss linear;
}
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.5; }
EOF

cat > "$MESH_DIR/system/fvSolution" << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object fvSolution; }
solvers
{
    p { solver GAMG; tolerance 1e-6; relTol 0.05; smoother GaussSeidel; }
    "(U|k|epsilon)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-6; relTol 0.1; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 1;
    consistent yes;
    residualControl { p 1e-4; U 1e-4; "(k|epsilon)" 1e-4; }
}
relaxationFactors
{
    equations { U 0.6; k 0.5; epsilon 0.5; }
}
EOF

cat > "$MESH_DIR/constant/transportProperties" << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object transportProperties; }
transportModel Newtonian;
nu [0 2 -1 0 0 0 0] 1.5e-05;
EOF

cat > "$MESH_DIR/constant/turbulenceProperties" << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object turbulenceProperties; }
simulationType RAS;
RAS { RASModel realizableKE; turbulence on; printCoeffs on; }
EOF

cd "$MESH_DIR"
echo "=== [PHI-FLOW:$RUN_TAG] Building shared symmetric mesh ==="
nice -n 19 blockMesh > log.blockMesh 2>&1
nice -n 19 surfaceFeatureExtract > log.surfaceFeatureExtract 2>&1
nice -n 19 snappyHexMesh -overwrite > log.snappyHexMesh 2>&1
nice -n 19 checkMesh > log.checkMesh 2>&1
grep -E "cells:|Mesh OK|FAILED" log.checkMesh | head -n 6
cp -f log.checkMesh "$OUT_ROOT/$RUN_TAG/log.checkMesh"

# Build the 3D ENU sampling cloud list once (Python stdlib only)
python3 "$GRID_POINTS_PY" "$MESH_DIR/system/cloudPoints"

# ---------- Run each wind direction serially at nice -n 19 ----------
for DEG in $DIRECTIONS; do
    CASE_DIR="$RUN_ROOT/dir_${RUN_TAG}_${DEG}"
    rm -rf "$CASE_DIR"
    cp -r "$MESH_DIR" "$CASE_DIR"
    cd "$CASE_DIR"

    # Compute flowDir unit vector and assign each lateral patch inlet vs outlet
    read -r EX EY U_INIT_X U_INIT_Y BC_WEST BC_EAST BC_SOUTH BC_NORTH < <(python3 -c "
import math
th = math.radians(float($DEG))
ex, ey = math.cos(th), math.sin(th)
# outward normals: west(-1,0), east(1,0), south(0,-1), north(0,1)
def side(nx, ny):
    return 'inlet' if (nx*ex + ny*ey) < -1e-6 else 'outlet'
print(f'{ex:.8f} {ey:.8f} {8.0*ex:.4f} {8.0*ey:.4f} {side(-1,0)} {side(1,0)} {side(0,-1)} {side(0,1)}')
")

    write_u_patch() {
        local name="$1" role="$2"
        if [ "$role" = "inlet" ]; then
            cat << PEOF
    $name
    {
        type atmBoundaryLayerInletVelocity;
        flowDir ($EX $EY 0);
        zDir (0 0 1);
        Uref 8.0;
        Zref 20.0;
        z0 uniform 0.05;
        d uniform 0.0;
        zGround uniform 0.0;
        value \$internalField;
    }
PEOF
        else
            cat << PEOF
    $name { type inletOutlet; inletValue uniform (0 0 0); value \$internalField; }
PEOF
        fi
    }

    write_k_patch() {
        local name="$1" role="$2"
        if [ "$role" = "inlet" ]; then
            cat << PEOF
    $name
    {
        type atmBoundaryLayerInletK;
        flowDir ($EX $EY 0);
        zDir (0 0 1);
        Uref 8.0;
        Zref 20.0;
        z0 uniform 0.05;
        d uniform 0.0;
        zGround uniform 0.0;
        value \$internalField;
    }
PEOF
        else
            cat << PEOF
    $name { type inletOutlet; inletValue \$internalField; value \$internalField; }
PEOF
        fi
    }

    write_e_patch() {
        local name="$1" role="$2"
        if [ "$role" = "inlet" ]; then
            cat << PEOF
    $name
    {
        type atmBoundaryLayerInletEpsilon;
        flowDir ($EX $EY 0);
        zDir (0 0 1);
        Uref 8.0;
        Zref 20.0;
        z0 uniform 0.05;
        d uniform 0.0;
        zGround uniform 0.0;
        value \$internalField;
    }
PEOF
        else
            cat << PEOF
    $name { type inletOutlet; inletValue \$internalField; value \$internalField; }
PEOF
        fi
    }

    write_p_patch() {
        local name="$1" role="$2"
        if [ "$role" = "inlet" ]; then
            echo "    $name { type zeroGradient; }"
        else
            echo "    $name { type fixedValue; value uniform 0; }"
        fi
    }

    # Consistent Richards-Hoxey values at z=20 m, Uref=8.0, z0=0.05:
    # u* = 0.41*8/ln(20.05/0.05) = 0.5472 m/s, k = u*^2/sqrt(0.09) = 0.998 m2/s2, eps = u*^3/(0.41*20) = 0.020 m2/s3
    {
        echo 'FoamFile { version 2.0; format ascii; class volVectorField; object U; }'
        echo 'dimensions [0 1 -1 0 0 0 0];'
        echo "internalField uniform ($U_INIT_X $U_INIT_Y 0);"
        echo 'boundaryField {'
        write_u_patch west "$BC_WEST"
        write_u_patch east "$BC_EAST"
        write_u_patch south "$BC_SOUTH"
        write_u_patch north "$BC_NORTH"
        echo '    top { type symmetryPlane; }'
        echo '    ground { type noSlip; }'
        echo '    building { type noSlip; }'
        echo '}'
    } > 0/U

    {
        echo 'FoamFile { version 2.0; format ascii; class volScalarField; object p; }'
        echo 'dimensions [0 2 -2 0 0 0 0];'
        echo 'internalField uniform 0;'
        echo 'boundaryField {'
        write_p_patch west "$BC_WEST"
        write_p_patch east "$BC_EAST"
        write_p_patch south "$BC_SOUTH"
        write_p_patch north "$BC_NORTH"
        echo '    top { type symmetryPlane; }'
        echo '    ground { type zeroGradient; }'
        echo '    building { type zeroGradient; }'
        echo '}'
    } > 0/p

    {
        echo 'FoamFile { version 2.0; format ascii; class volScalarField; object k; }'
        echo 'dimensions [0 2 -2 0 0 0 0];'
        echo 'internalField uniform 1.0;'
        echo 'boundaryField {'
        write_k_patch west "$BC_WEST"
        write_k_patch east "$BC_EAST"
        write_k_patch south "$BC_SOUTH"
        write_k_patch north "$BC_NORTH"
        echo '    top { type symmetryPlane; }'
        echo '    ground { type kqRWallFunction; value $internalField; }'
        echo '    building { type kqRWallFunction; value $internalField; }'
        echo '}'
    } > 0/k

    {
        echo 'FoamFile { version 2.0; format ascii; class volScalarField; object epsilon; }'
        echo 'dimensions [0 2 -3 0 0 0 0];'
        echo 'internalField uniform 0.02;'
        echo 'boundaryField {'
        write_e_patch west "$BC_WEST"
        write_e_patch east "$BC_EAST"
        write_e_patch south "$BC_SOUTH"
        write_e_patch north "$BC_NORTH"
        echo '    top { type symmetryPlane; }'
        echo '    ground { type epsilonWallFunction; value $internalField; }'
        echo '    building { type epsilonWallFunction; value $internalField; }'
        echo '}'
    } > 0/epsilon

    # Blocken et al. (2007): Ks = 9.793 * z0 / Cs = 9.793 * 0.05 / 1.0 = 0.490 m <= z_p
    cat > 0/nut << 'EOF'
FoamFile { version 2.0; format ascii; class volScalarField; object nut; }
dimensions [0 2 -1 0 0 0 0];
internalField uniform 0;
boundaryField
{
    west     { type calculated; value uniform 0; }
    east     { type calculated; value uniform 0; }
    south    { type calculated; value uniform 0; }
    north    { type calculated; value uniform 0; }
    top      { type symmetryPlane; }
    ground   { type nutkRoughWallFunction; Ks uniform 0.49; Cs uniform 1.0; value uniform 0; }
    building { type nutkWallFunction; value uniform 0; }
}
EOF

    # Stage 1: 120 iters bounded upwind
    echo "=== [PHI-FLOW:$RUN_TAG] dir=${DEG}deg stage1 (upwind) ==="
    nice -n 19 simpleFoam > log.simpleFoam.stage1 2>&1

    # Stage 2: switch U to 2nd-order linearUpwind and run to 550
    sed -i 's/endTime         120;/endTime         550;/' system/controlDict
    sed -i 's/startFrom       startTime;/startFrom       latestTime;/' system/controlDict
    sed -i 's/writeInterval   120;/writeInterval   430;/' system/controlDict
    sed -i 's/div(phi,U)                      bounded Gauss upwind;/div(phi,U)                      bounded Gauss linearUpwind grad(U);/' system/fvSchemes
    echo "=== [PHI-FLOW:$RUN_TAG] dir=${DEG}deg stage2 (linearUpwind) ==="
    nice -n 19 simpleFoam > log.simpleFoam.stage2 2>&1

    # Diagnostics: yPlus + bounding count in last 200 lines
    nice -n 19 postProcess -func yPlus -latestTime > log.yPlus 2>&1 || true
    BOUND_TAIL=$(tail -n 200 log.simpleFoam.stage2 | grep -c "bounding" || true)
    echo "dir=${DEG}deg done | trailing_bounding=${BOUND_TAIL}"

    # Export full 3D regular ENU cloud CSV + centerline/vertical profile CSVs
    cat > system/sampleCloud << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object sampleCloud; }
type            sets;
libs            (sampling);
interpolationScheme cellPoint;
setFormat       csv;
fields          (U p k);
sets
{
    enu_grid_3d
    {
        type    cloud;
        axis    xyz;
        #include "cloudPoints"
    }
    wake_centerline_z10
    {
        type    uniform;
        axis    x;
        start   (-45 0 10);
        end     ( 45 0 10);
        nPoints 46;
    }
    leeward_vertical_x20
    {
        type    uniform;
        axis    z;
        start   (20 0 1);
        end     (20 0 45);
        nPoints 45;
    }
}
EOF
    nice -n 19 postProcess -func sampleCloud -latestTime > log.sample 2>&1
    LATEST_TIME=$(ls -1 postProcessing/sampleCloud | sort -n | tail -n 1)
    DEST="$OUT_ROOT/$RUN_TAG/dir_${DEG}"
    mkdir -p "$DEST"
    cp -f "postProcessing/sampleCloud/$LATEST_TIME/"*.csv "$DEST/"
    cp -f log.simpleFoam.stage2 log.yPlus "$DEST/"
    echo "dir=${DEG}deg saved -> $DEST (time=$LATEST_TIME)"
done

echo "=== [PHI-FLOW:$RUN_TAG] ALL DIRECTIONS COMPLETE ==="
