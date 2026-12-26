# Verification and Validation Plan

## Verification

Verification checks whether the numerical and software implementation is functioning as intended.

- [ ] Geometry dimensions and coordinate-system checks.
- [ ] Mesh-quality assessment.
- [ ] Solver residual and convergence review.
- [ ] Conservation and continuity diagnostics.
- [ ] Mesh-sensitivity study for selected cases.
- [ ] Reproducible boundary-condition configuration.
- [ ] Sensor-coordinate sampling tests.
- [ ] Reconstruction code unit tests.
- [ ] Clean-run reproducibility.

## Validation

Validation checks whether the model adequately represents the physical system for a defined purpose.

Potential evidence includes:
- Published canonical CFD benchmark cases.
- Wind-tunnel measurements.
- Independent urban flow datasets.
- Field measurements with documented instrumentation and uncertainty.

## Evaluation discipline

Do not use the same CFD field both to tune a method and to claim independent validation. Separate training, tuning, and test geometries or conditions. Report spatial error maps, local failure cases, and uncertainty—not only aggregate metrics.

A numerical benchmark is not automatically validation for real urban conditions or aviation safety.
