#!/usr/bin/env bash
# Phase 3: Coarse OpenFOAM v2406 steady-RANS (kOmegaSST) for Abuja CBD (S1_area_proxy).
# Strictly serial at nice -n 19 in ~/phi_flow_runs/abuja_cbd (never touches reactingFoam!).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
RUN_DIR="${RUN_DIR:-$HOME/phi_flow_runs/abuja_cbd_s1}"
OUT_DIR="$REPO_ROOT/results/abuja_cbd_exp/openfoam_s1_coarse"
STL_SRC="$REPO_ROOT/results/abuja_cbd_exp/geometry/abuja_cbd_S1_area_proxy.stl"

case "$RUN_DIR" in
    ""|"/"|"$HOME") echo "Refusing unsafe RUN_DIR='$RUN_DIR'"; exit 1 ;;
esac

set +e +u
source /usr/lib/openfoam/openfoam2406/etc/bashrc || true
set -e -u

rm -rf "$RUN_DIR"
mkdir -p "$RUN_DIR/0" "$RUN_DIR/constant/triSurface" "$RUN_DIR/system" "$OUT_DIR"
cp -f "$STL_SRC" "$RUN_DIR/constant/triSurface/abuja_cbd.stl"
cd "$RUN_DIR"

# Domain padded around actual STL bbox [-69.6, 343.3] x [-225.9, 255.7] x [0, 28]
# Domain: [-220, 500] x [-360, 400] x [0, 140] m  (720 x 760 x 140 m, ~5H height)
cat > system/controlDict << 'EOF'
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

cat > system/blockMeshDict << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object blockMeshDict; }
scale 1;
vertices
(
    (-220 -360   0)
    ( 500 -360   0)
    ( 500  400   0)
    (-220  400   0)
    (-220 -360 140)
    ( 500 -360 140)
    ( 500  400 140)
    (-220  400 140)
);
blocks
(
    hex (0 1 2 3 4 5 6 7) (48 50 20) simpleGrading (1 1 2.2)
);
edges ();
boundary
(
    inlet  { type patch; faces ((0 4 7 3)); }
    outlet { type patch; faces ((2 6 5 1)); }
    sides  { type symmetry; faces ((0 1 5 4) (3 7 6 2)); }
    top    { type symmetryPlane; faces ((4 5 6 7)); }
    ground { type wall; faces ((0 3 2 1)); }
);
EOF

cat > system/surfaceFeatureExtractDict << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object surfaceFeatureExtractDict; }
abuja_cbd.stl
{
    extractionMethod extractFromSurface;
    extractFromSurfaceCoeffs { includedAngle 150; }
    writeObj yes;
}
EOF

cat > system/snappyHexMeshDict << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object snappyHexMeshDict; }
castellatedMesh true;
snap            true;
addLayers       false;
geometry
{
    abuja_cbd.stl { type triSurfaceMesh; name abuja_cbd; }
    cbdBox { type searchableBox; min (-95 -245 0); max (385 280 55); }
};
castellatedMeshControls
{
    maxLocalCells 300000;
    maxGlobalCells 350000;
    minRefinementCells 10;
    maxLoadUnbalance 0.10;
    nCellsBetweenLevels 2;
    features ();
    refinementSurfaces
    {
        abuja_cbd { level (1 2); patchInfo { type wall; } }
    }
    resolveFeatureAngle 30;
    refinementRegions
    {
        cbdBox { mode inside; levels ((1E15 1)); }
    }
    locationInMesh (-160.3 -10.7 80.3);
    allowFreeStandingZoneFaces true;
}
snapControls
{
    nSmoothPatch 3;
    tolerance 2.0;
    nSolveIter 25;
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

cat > system/fvSchemes << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object fvSchemes; }
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; grad(U) cellLimited Gauss linear 1; }
divSchemes
{
    default                         none;
    div(phi,U)                      bounded Gauss upwind;
    div(phi,k)                      bounded Gauss upwind;
    div(phi,omega)                  bounded Gauss upwind;
    div((nuEff*dev2(T(grad(U)))))   Gauss linear;
}
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.5; }
wallDist { method meshWave; }
EOF

cat > system/fvSolution << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object fvSolution; }
solvers
{
    p { solver GAMG; tolerance 1e-6; relTol 0.05; smoother GaussSeidel; }
    "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-6; relTol 0.1; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 1;
    consistent yes;
    residualControl { p 1e-4; U 1e-4; "(k|omega)" 1e-4; }
}
relaxationFactors
{
    equations { U 0.6; k 0.5; omega 0.5; }
}
EOF

cat > constant/transportProperties << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object transportProperties; }
transportModel Newtonian;
nu [0 2 -1 0 0 0 0] 1.5e-05;
EOF

cat > constant/turbulenceProperties << 'EOF'
FoamFile { version 2.0; format ascii; class dictionary; object turbulenceProperties; }
simulationType RAS;
RAS { RASModel kOmegaSST; turbulence on; printCoeffs on; }
EOF

# Consistent Richards-Hoxey ABL (Uref=8.0 at Zref=20 m, z0=0.05 m, d=0, Ks=0.49 m, Cs=1.0)
cat > 0/U << 'EOF'
FoamFile { version 2.0; format ascii; class volVectorField; object U; }
dimensions [0 1 -1 0 0 0 0];
internalField uniform (8 0 0);
boundaryField
{
    inlet
    {
        type atmBoundaryLayerInletVelocity;
        flowDir (1 0 0);
        zDir (0 0 1);
        Uref 8.0;
        Zref 20.0;
        z0 uniform 0.05;
        d uniform 0.0;
        zGround uniform 0.0;
        value $internalField;
    }
    outlet { type inletOutlet; inletValue uniform (0 0 0); value $internalField; }
    sides  { type symmetry; }
    top    { type symmetryPlane; }
    ground { type noSlip; }
    abuja_cbd { type noSlip; }
}
EOF

cat > 0/p << 'EOF'
FoamFile { version 2.0; format ascii; class volScalarField; object p; }
dimensions [0 2 -2 0 0 0 0];
internalField uniform 0;
boundaryField
{
    inlet  { type zeroGradient; }
    outlet { type fixedValue; value uniform 0; }
    sides  { type symmetry; }
    top    { type symmetryPlane; }
    ground { type zeroGradient; }
    abuja_cbd { type zeroGradient; }
}
EOF

cat > 0/k << 'EOF'
FoamFile { version 2.0; format ascii; class volScalarField; object k; }
dimensions [0 2 -2 0 0 0 0];
internalField uniform 1.0;
boundaryField
{
    inlet
    {
        type atmBoundaryLayerInletK;
        flowDir (1 0 0);
        zDir (0 0 1);
        Uref 8.0;
        Zref 20.0;
        z0 uniform 0.05;
        d uniform 0.0;
        zGround uniform 0.0;
        value $internalField;
    }
    outlet { type inletOutlet; inletValue $internalField; value $internalField; }
    sides  { type symmetry; }
    top    { type symmetryPlane; }
    ground { type kqRWallFunction; value $internalField; }
    abuja_cbd { type kqRWallFunction; value $internalField; }
}
EOF

cat > 0/omega << 'EOF'
FoamFile { version 2.0; format ascii; class volScalarField; object omega; }
dimensions [0 0 -1 0 0 0 0];
internalField uniform 0.25;
boundaryField
{
    inlet
    {
        type atmBoundaryLayerInletOmega;
        flowDir (1 0 0);
        zDir (0 0 1);
        Uref 8.0;
        Zref 20.0;
        z0 uniform 0.05;
        d uniform 0.0;
        zGround uniform 0.0;
        value $internalField;
    }
    outlet { type inletOutlet; inletValue $internalField; value $internalField; }
    sides  { type symmetry; }
    top    { type symmetryPlane; }
    ground { type omegaWallFunction; value $internalField; }
    abuja_cbd { type omegaWallFunction; value $internalField; }
}
EOF

cat > 0/nut << 'EOF'
FoamFile { version 2.0; format ascii; class volScalarField; object nut; }
dimensions [0 2 -1 0 0 0 0];
internalField uniform 0;
boundaryField
{
    inlet  { type calculated; value uniform 0; }
    outlet { type calculated; value uniform 0; }
    sides  { type symmetry; }
    top    { type symmetryPlane; }
    ground { type nutkRoughWallFunction; Ks uniform 0.49; Cs uniform 1.0; value uniform 0; }
    abuja_cbd { type nutkWallFunction; value uniform 0; }
}
EOF

echo "=== [ABUJA S1] Meshing ==="
nice -n 19 blockMesh > log.blockMesh 2>&1
nice -n 19 surfaceFeatureExtract > log.surfaceFeatureExtract 2>&1
nice -n 19 snappyHexMesh -overwrite > log.snappyHexMesh 2>&1
nice -n 19 checkMesh > log.checkMesh 2>&1
grep -E "cells:|Mesh OK|FAILED|Max non-orthogonality" log.checkMesh | head -n 10

echo "=== [ABUJA S1] Stage 1: simpleFoam kOmegaSST (upwind, 120 iters) ==="
nice -n 19 simpleFoam > log.simpleFoam.stage1 2>&1

echo "=== [ABUJA S1] Stage 2: simpleFoam kOmegaSST (linearUpwind, ->450) ==="
sed -i 's/endTime         120;/endTime         450;/' system/controlDict
sed -i 's/startFrom       startTime;/startFrom       latestTime;/' system/controlDict
sed -i 's/writeInterval   120;/writeInterval   330;/' system/controlDict
sed -i 's/div(phi,U)                      bounded Gauss upwind;/div(phi,U)                      bounded Gauss linearUpwind grad(U);/' system/fvSchemes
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
echo "=== [ABUJA S1] COMPLETE -> $OUT_DIR (time=$LATEST) ==="
