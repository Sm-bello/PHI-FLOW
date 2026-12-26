# Scientific Foundations

## 1. Urban flow physics

Urban flow depends on geometry, incoming atmospheric conditions, surface properties, stability, and the relevant length and time scales. Buildings may generate separation, wakes, channelled flow, recirculation, and turbulence.

The selected physical model must match the intended regime. Do not describe a steady or simplified CFD case as a complete representation of transient urban atmospheric flow.

## 2. Atmospheric boundary conditions

Document the inflow profile, turbulence quantities or model, roughness treatment, thermal assumptions, and outlet and lateral boundary conditions. State whether the case represents a neutral, stable, or unstable atmospheric boundary layer, if that distinction is modelled.

## 3. Governing equations

For incompressible flow, a common baseline is the continuity equation and Navier–Stokes momentum equations. The chosen turbulence closure, numerical discretisation, and boundary conditions must be documented.

A physics-informed learning loss should reflect the actual governing equations and boundary conditions used by the reference model. Penalising a generic equation without matching the physical assumptions can create misleading confidence.

## 4. Sparse sensing

Virtual sensors sample a reference field at selected positions and times. Record sensor coordinates, measured variables, sampling interval, noise model, missing-data assumptions, and placement strategy.

Simulation-derived observations are synthetic. They are not independent real-world measurements.

## 5. Reconstruction

Begin with interpretable baselines such as nearest-neighbour, inverse-distance weighting, radial basis functions, or other suitable interpolation. Compare more advanced methods against the same held-out reference data and sensor layouts.

## 6. Reduced-order modelling and assimilation

Methods such as proper orthogonal decomposition (POD), dynamic mode decomposition (DMD), and ensemble-based data assimilation may be explored where their assumptions are appropriate. Document truncation, covariance, regularisation, and update choices.

## 7. Uncertainty and generalisation

Distinguish measurement noise, geometry uncertainty, boundary-condition uncertainty, model-form uncertainty, and numerical error. Test on geometries, flow conditions, and sensor layouts not used during model development.

## 8. Safety relevance

A reconstructed flow field may inform research into local environmental awareness, but it must not be treated as a safety guarantee. Operational use requires independent evidence, hazard analysis, fail-safe behaviour, and regulatory approval.
