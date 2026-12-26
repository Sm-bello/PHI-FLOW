# PHI-FLOW
### Physics-Informed Urban Aerodynamic Reconstruction and Virtual Sensing

**An engineering research initiative by Physics Hybrid Integrity Lab (PHI Lab).**

[![Research](https://img.shields.io/badge/Research-Urban%20Air%20Mobility-blue)]()
[![Domain](https://img.shields.io/badge/Domain-Aerospace%20Engineering-0A66C2)]()
[![Approach](https://img.shields.io/badge/Approach-Physics--Informed-success)]()
[![Status](https://img.shields.io/badge/Status-Research%20%26%20Development-orange)]()

---

## 1. Overview

PHI-FLOW is a simulation-first aerospace research initiative investigating physics-informed virtual sensing and three-dimensional airflow reconstruction for safe Urban Air Mobility (UAM) operations.

As electric vertical take-off and landing (eVTOL) aircraft become increasingly relevant to future urban transportation, understanding the aerodynamic environment surrounding these vehicles becomes a critical engineering challenge.

Buildings, urban canyons, atmospheric turbulence, wind shear and transient gusts can produce highly variable airflow conditions.

Conventional physical sensing systems provide observations at discrete locations. However, safe aerodynamic decision-making may require a broader understanding of the surrounding flow field.

PHI-FLOW investigates how computational fluid dynamics, sparse sensor observations, physical constraints and intelligent reconstruction algorithms can be combined to estimate unobserved aerodynamic conditions.

The objective is to develop an intelligent aerodynamic environment digital twin capable of reconstructing, visualizing and quantifying uncertainty in urban airflow fields.

## 2. Scientific Motivation

Urban environments introduce complex aerodynamic conditions.

Aircraft operating around buildings may encounter:

- Localized wind acceleration.
- Flow separation.
- Atmospheric turbulence.
- Wind shear.
- Recirculation regions.
- Transient gusts.
- Building-induced vortical structures.
- Rotor-wake interactions.

Measuring the complete three-dimensional atmospheric environment using physical sensors alone is impractical.

Virtual sensing offers a complementary approach: estimate unmeasured aerodynamic quantities from available observations and governing physical relationships.

PHI-FLOW investigates this problem through computational aerodynamics and physics-informed intelligence.

## 3. Research Objectives

The project is organized around seven objectives:

1. Develop computational representations of urban atmospheric environments.
2. Simulate three-dimensional urban airflow using CFD.
3. Generate virtual sensor observations from validated reference simulations.
4. Reconstruct unobserved velocity and pressure fields from sparse measurements.
5. Investigate physics-informed machine learning and reduced-order reconstruction.
6. Quantify reconstruction uncertainty and robustness to sensor failures.
7. Integrate the resulting models into an aerodynamic digital twin for UAM research.

## 4. Computational Architecture

The proposed engineering architecture follows this pipeline:

```text
URBAN GEOMETRY GENERATION
           |
           v
ATMOSPHERIC BOUNDARY CONDITIONS
           |
           v
CFD FLOW SIMULATION
           |
           v
REFERENCE FLOW-FIELD DATASET
           |
           v
VIRTUAL SENSOR GENERATION
           |
           v
SPARSE MEASUREMENT INGESTION
           |
           v
PHYSICS-INFORMED RECONSTRUCTION
           |
           v
UNCERTAINTY QUANTIFICATION
           |
           v
3D AERODYNAMIC DIGITAL TWIN
           |
           v
UAM OPERATIONAL SAFETY RESEARCH
```

## 5. Proposed Technology Stack

| Engineering function | Candidate technologies |
|---|---|
| CFD simulation | OpenFOAM, SU2 |
| Geometry generation | FreeCAD, Blender |
| Scientific computing | Python, NumPy, SciPy |
| Data processing | Pandas, Xarray |
| Machine learning | PyTorch |
| Physics-informed modelling | PINNs, neural operators |
| Reduced-order modelling | POD, DMD |
| Data assimilation | Ensemble Kalman methods |
| Visualization | ParaView, PyVista |
| Data storage | HDF5, Parquet, PostgreSQL |
| Digital twin services | FastAPI |

The implementation will prioritize accessible open-source tools and CPU-compatible initial experiments.

## 6. Research Modules

### Module A — Urban Geometry Engine
Parametric building layouts, urban canyon geometries, computational domains and mesh generation.

### Module B — Atmospheric Flow Simulator
Boundary-layer profiles, wind direction, turbulence, gusts and building-induced aerodynamic effects.

### Module C — Virtual Sensor Framework
Configurable sensor locations, synthetic observations, measurement noise, missing data and sensor configurations.

### Module D — Flow Reconstruction Engine
Three-dimensional velocity and pressure reconstruction using sparse observations and physical constraints.

### Module E — Physics-Informed Intelligence
PINNs, neural operators, reduced-order models, hybrid CFD/ML methods and uncertainty-aware inference.

### Module F — Aerodynamic Digital Twin
Flow-field visualization, temporal updates, reconstruction diagnostics and aerodynamic hazard assessment.

### Module G — UAM Safety Research
Investigation of how reconstructed flow information can contribute to wind awareness, route assessment, landing-site evaluation and operational decision support.

## 7. Proposed Research Experiments

The initial computational campaign will investigate:

1. Wind flow around an isolated building.
2. Flow behaviour within an urban canyon.
3. Aerodynamic effects of varying building heights.
4. Different atmospheric wind directions and velocities.
5. Transient gust propagation.
6. Sparse virtual sensor configurations.
7. Reconstruction under sensor noise and missing measurements.
8. Generalization to previously unseen urban geometries.
9. More advanced eVTOL and rotor-wake interaction scenarios.

Each experiment will have a documented CFD reference, sensor configuration, reconstruction task and evaluation methodology.

## 8. Performance Evaluation

Reconstruction quality must be quantitatively evaluated.

Candidate metrics include:

- Velocity-field RMSE.
- Normalized reconstruction error.
- Pressure-field reconstruction accuracy.
- Vorticity reconstruction error.
- Spatial reconstruction coverage.
- Temporal prediction accuracy.
- Uncertainty calibration.
- Robustness to sensor loss.
- Inference latency.
- Generalization across geometries and atmospheric conditions.

Independent simulation cases and suitable experimental reference datasets will be used to assess model performance.

## 9. Development Roadmap

- [✅] Establish the aerodynamic research baseline.
- [✅] Develop initial parametric urban geometries.
- [✅] Implement baseline CFD simulations.
- [✅] Generate reference airflow datasets.
- [✅] Develop virtual sensor configurations.
- [✅] Implement sparse flow reconstruction.
- [✅] Compare physics-informed and conventional reconstruction methods.
- [✅] Introduce uncertainty quantification.
- [✅] Investigate temporal flow reconstruction.
- [✅] Develop an aerodynamic digital twin.
- [✅] Evaluate real-time inference feasibility.
- [✅] Investigate experimental validation pathways.

## 10. Scientific Integrity and Safety

PHI-FLOW is initially an experimental research and computational engineering platform.

A reconstructed aerodynamic field is not automatically equivalent to a directly measured field.

The project will explicitly distinguish:

- CFD reference solutions.
- Synthetic sensor measurements.
- Reconstructed flow fields.
- Independent experimental observations.
- Model uncertainty.

Results will be evaluated against independent references.

The project does not claim flight certification or immediate suitability for flight-critical control. Any eventual operational integration would require extensive validation, safety engineering and regulatory assessment.

## 11. Expected Research Contributions

Potential contributions include:

- A reusable urban aerodynamic simulation environment.
- A virtual sensing framework for sparse aerodynamic measurements.
- Physics-informed three-dimensional flow reconstruction.
- Robust reconstruction under sensor noise and measurement loss.
- Uncertainty-aware aerodynamic digital twin architecture.
- A computational foundation for future UAM environmental awareness systems.

These are intended research contributions, subject to implementation and validation.

## 12. Research Philosophy

We believe that safe autonomous aviation requires more than knowing where an aircraft is.

It also requires understanding the physical environment through which it moves.

PHI-FLOW investigates how physics-based simulation, sparse sensing and intelligent reconstruction can make complex aerodynamic environments more observable.

**Simulate the environment. Reconstruct the physics. Quantify uncertainty. Enable safer aviation.**

---

## About PHI Lab

PHI Lab (Physics Hybrid Integrity Lab) is an aerospace and engineering research organization developing intelligent systems at the intersection of physics, artificial intelligence, simulation and real-time deployment.

Website: https://penelope-inc.vercel.app

GitHub: https://github.com/PHI-Lab-Aerospace

---

*Research status: Active research and computational architecture development.*
