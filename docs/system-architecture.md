# System Architecture

## Design principle

PHI-FLOW separates geometry, CFD, virtual sensing, reconstruction, uncertainty, and visualisation so that each stage can be tested independently.

## Logical flow

```text
Geometry and terrain
  -> Computational domain and mesh
  -> Atmospheric boundary conditions
  -> CFD reference solution
  -> Virtual sensor sampling
  -> Sparse observation set
  -> Baseline reconstruction
  -> Reduced-order / assimilation / physics-informed methods
  -> Error and uncertainty analysis
  -> Visualisation and reporting
```

## Module contracts

### Geometry
Input: versioned geometry and domain configuration.
Output: reproducible geometry and mesh inputs.
Checks: dimensions, coordinate system, units, mesh quality.

### CFD
Input: mesh, fluid properties, initial and boundary conditions, solver settings.
Output: converged or explicitly non-converged flow solution.
Checks: residuals, conservation diagnostics, mesh sensitivity.

### Sensors
Input: reference flow field and sensor layout.
Output: sampled observations with metadata.
Checks: coordinate mapping, interpolation method, noise configuration.

### Reconstruction
Input: sparse observations and optional prior model.
Output: estimated flow field.
Checks: baseline comparison, held-out error, physical diagnostics.

### Uncertainty
Input: observations, model, and uncertainty assumptions.
Output: spatial uncertainty estimates or sensitivity summaries.
Checks: calibration and coverage where probabilistic claims are made.

## Data exchange

Use documented formats appropriate to each tool, such as VTK/XDMF/HDF5 for field data and CSV/Parquet/JSON for experiment metadata. Include units, coordinate conventions, and field definitions.

## Model status

Use `planned`, `prototype`, `verified`, or `validated_for_defined_use`. The last status requires independent validation evidence and a stated domain.
