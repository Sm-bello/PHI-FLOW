# PHI-FLOW
### Physics-Informed Urban Flow Reconstruction and Virtual Sensing for Safe Urban Air Mobility

<p align="left">
  <img src="https://img.shields.io/badge/Research-Active%20Development-blue" alt="Research status">
  <img src="https://img.shields.io/badge/Approach-Physics--First-orange" alt="Physics first">
  <img src="https://img.shields.io/badge/Validation-Simulation--First-lightgrey" alt="Simulation first">
  <img src="https://img.shields.io/badge/Organization-PHI%20Lab-111111" alt="PHI Lab">
</p>

<img width="812" height="628" alt="Screenshot 2026-12-26 105229" src="https://github.com/user-attachments/assets/e96a4101-a160-4745-8731-d1a02ff9c476" />


**PHI-FLOW** is a research framework for reconstructing three-dimensional urban airflow fields from sparse measurements and physics-based simulations, with a long-term application to safe **Urban Air Mobility (UAM)** and electric vertical take-off and landing (**eVTOL**) operations.

The project investigates how computational fluid dynamics (CFD), virtual sensing, reduced-order modelling, data assimilation, and physics-informed machine learning can be combined to estimate flow conditions in complex urban environments.

The central research challenge is to infer a spatially and temporally varying flow field from limited observations while preserving physical consistency and communicating uncertainty.

> **Research status (`v0.3.0`):** Simulation-first research framework under active development. See [`docs/preliminary-results-facts.md`](docs/preliminary-results-facts.md) for verified numbers, setups, and explicit limits.
>
> - **Verified:** `10/10 pytest` unit/contract/leakage tests; OpenFOAM v2406 `realizableKE` solver behaviour across 7 wind directions (`0°–90°`, `52,744` cells, `0` trailing `bounding` messages); 3-mesh GCI wake-length convergence (`GCI_fine = 0.72%`, medium→fine RMS `0.073 m/s`); CFD-only LODO + 200-seed Monte Carlo + 7-fault curves (`results/cfd_lodo_v03/report.md`); interactive `BENCHMARK` / `DEPLOYMENT-LIKE` dashboard.
> - **NOT yet validated:** Raw wind-tunnel station CSVs (AIJ Case A / Meng & Hibi 1998, CEDVAL) have not yet been ingested (FAC2 / hit-rate pending). Oblique CFD residuals (`15°–75°`) stopped at `endTime=450` above `1e-4` on `p`. Cross-geometry generalization, IDDES/LES, and eVTOL rotor wakes are not yet executed.
> - **NOT claimed:** Certified flight-safety software, guaranteed uncertainty under distribution shift (split-conformal coverage is **marginal** and **calibrated**, never **certified**), live CFD in the dashboard (dashboard banner states: *"Precomputed reference + live sparse reconstruction, NOT live CFD"*), or operational wind warnings.
>
> ### Reproducing `v0.3.0` from a clean checkout
> ```bash
> # 1. Unit, contract, leakage-guard, and fault-injector tests
> PYTHONPATH=src python -m pytest -v
> # 2. Multi-direction OpenFOAM v2406 CFD (WSL2/Linux, serial, nice -n 19)
> bash cfd/cases/aij_multidir/run_quadrant.sh
> bash cfd/cases/aij_multidir/run_gci.sh
> # 3. Analyze GCI + run CFD-only LODO, 200-seed MC, faults & reliability diagram
> PYTHONPATH=src python experiments/analyze_gci.py
> PYTHONPATH=src python experiments/run_phase1_phase2_phase3.py
> # 4. Launch interactive dashboard (BENCHMARK / DEPLOYMENT-LIKE)
> PYTHONPATH=src python -m phi_flow.api --port 8088
> ```

---

## 1. Research motivation

Urban environments create complex atmospheric flow patterns. Buildings, street canyons, roof geometry, terrain, and atmospheric conditions can produce local accelerations, recirculation regions, turbulence, and rapidly changing wind conditions.

These effects are relevant to low-altitude aviation, including UAM and eVTOL concepts. Yet a practical sensing network cannot measure the complete flow field at every location and instant.

This motivates a virtual-sensing problem: use a limited set of observations, together with a physics-based representation of the environment, to estimate flow conditions at uninstrumented locations.

A useful research system must address more than prediction accuracy. It must also examine:

- Physical consistency with conservation laws and boundary conditions.
- Sparse sensor placement and measurement quality.
- Urban geometry and atmospheric boundary conditions.
- Temporal variation and transient flow behaviour.
- Uncertainty in reconstructed flow fields.
- Generalisation to geometries and conditions not used for model fitting.
- Computational cost and the feasibility of timely updates.

## 2. Primary research question

**Can sparse urban wind measurements, combined with physics-based flow models, support reliable three-dimensional reconstruction of local airflow in built environments, and how should reconstruction uncertainty be represented for UAM research applications?**

The project will first establish CFD and interpolation baselines. Machine-learning methods will be introduced only after the data, governing physics, and baseline limitations are understood.

## 3. Objectives

1. Build parameterised representations of selected urban geometries.
2. Define atmospheric inflow, surface, and boundary conditions for controlled CFD cases.
3. Generate and verify baseline urban flow simulations.
4. Create virtual sensor locations and sample simulated flow fields at those locations.
5. Reconstruct the flow field from sparse observations using transparent baseline methods.
6. Compare reduced-order, data-assimilation, and physics-informed approaches.
7. Quantify uncertainty and identify conditions where reconstruction is unreliable.
8. Evaluate computational cost and the potential for future real-time deployment.
9. Define a validation pathway using independent CFD cases, wind-tunnel data, or field measurements where available.

## 4. Scope and safety boundaries

### Included

- Idealised and documented urban geometries.
- Atmospheric boundary-layer modelling.
- CFD-based flow-field generation.
- Sparse virtual sensor sampling.
- Interpolation and reduced-order reconstruction baselines.
- Data assimilation and physics-informed learning research.
- Uncertainty quantification.
- Offline evaluation of reconstruction performance.
- Research-oriented visualisation and digital-twin architecture.

### Not claimed

- Certified UAM route planning or flight guidance.
- Operational collision avoidance or aircraft control.
- Guaranteed detection of hazardous gusts or turbulence.
- Validated performance in every city or weather condition.
- Real-time safety assurance based only on simulation.
- Replacement of onboard aircraft sensors, approved procedures, or air traffic services.

Any future safety-related use would require independent validation, hazard analysis, regulatory engagement, and appropriately qualified engineering.

## 5. System architecture

```text
Urban geometry and terrain
             |
             v
 Atmospheric boundary conditions
             |
             v
       Baseline urban CFD
             |
             v
   Reference 3D flow-field data
             |
             +----------------------+
             |                      |
             v                      v
   Virtual sensor sampling    Reference evaluation
             |
             v
     Sparse observations
             |
             v
 Baseline reconstruction methods
             |
             v
 Reduced-order / data assimilation
             |
             v
 Physics-informed ML (optional)
             |
             v
 Uncertainty and error assessment
             |
             v
 Visualisation and research digital twin
```

The reference flow field is used for controlled evaluation in simulation. It must not be confused with independent real-world ground truth.

## 6. Proposed research modules

| Module | Purpose | Initial output |
|---|---|---|
| `geometry` | Generate or import urban configurations | Versioned geometry cases |
| `atmosphere` | Define inflow and atmospheric boundary conditions | Boundary-condition configurations |
| `cfd` | Run baseline urban flow simulations | Reference flow fields |
| `sensors` | Sample flow at sparse virtual sensor locations | Synthetic sensor observations |
| `reconstruction` | Estimate unsensed flow using baseline methods | Reconstructed velocity fields |
| `reduced_order` | Explore POD/DMD and other reduced representations | Reduced-order models |
| `assimilation` | Combine observations and model state | Updated flow estimates |
| `physics_ml` | Evaluate physics-informed learning methods | Benchmarkable learned models |
| `uncertainty` | Quantify reconstruction uncertainty | Error and uncertainty fields |
| `visualisation` | Inspect flow fields and sensor coverage | Reproducible visual outputs |

These are planned module boundaries, not claims that all modules are implemented.

## 7. Computational approach

The project follows a physics-first sequence:

1. Define geometry, domain, flow regime, and boundary conditions.
2. Establish a CFD baseline with documented numerical settings.
3. Verify mesh and numerical sensitivity for selected cases.
4. Sample the reference solution at controlled virtual sensor locations.
5. Implement simple reconstruction baselines.
6. Evaluate reconstruction error across sensor densities and layouts.
7. Add reduced-order modelling or data assimilation where justified.
8. Introduce physics-informed machine learning only when it offers a measurable advantage.
9. Assess uncertainty, generalisation, and computational cost.

### Candidate tools

- **OpenFOAM:** open-source CFD for selected incompressible or appropriate flow cases.
- **SU2:** alternative CFD capability where suitable.
- **Python:** orchestration, data processing, analysis, and experiment management.
- **NumPy / SciPy:** numerical methods and interpolation.
- **PyTorch:** optional learned reconstruction and physics-informed models.
- **POD / DMD:** reduced-order flow representations.
- **ParaView / PyVista:** flow-field inspection and visualisation.
- **FreeCAD / Blender:** geometry preparation where appropriate.
- **HDF5 / XDMF / VTK / Parquet:** simulation and observation data exchange.

Tool selection must be based on the governing equations, flow regime, mesh requirements, and validation plan.

## 8. Initial experiments

| ID | Experiment | Main question |
|---|---|---|
| FLOW-EXP-001 | Idealised urban geometry | Can the geometry and domain be reproduced reliably? |
| FLOW-EXP-002 | Atmospheric inflow baseline | Are boundary conditions defined and documented consistently? |
| FLOW-EXP-003 | Baseline urban CFD | What reference flow structures appear in the selected case? |
| FLOW-EXP-004 | Virtual sensor sampling | How does sensor count and placement affect observability? |
| FLOW-EXP-005 | Interpolation baseline | How well do simple methods reconstruct unsensed locations? |
| FLOW-EXP-006 | Reduced-order reconstruction | Can a lower-dimensional representation preserve important flow features? |
| FLOW-EXP-007 | Uncertainty evaluation | Where and under what conditions is reconstruction unreliable? |

## 9. Evaluation metrics

Metrics should be selected to match the intended use and reported with units and definitions. Candidate measures include:

- Mean absolute error (MAE) and root mean square error (RMSE) for velocity components.
- Vector velocity error and relative error, where meaningful.
- Spatially resolved error maps.
- Error in derived quantities only where their numerical definition is robust.
- Divergence or continuity residuals as physical-consistency diagnostics.
- Sensor-density and sensor-placement sensitivity.
- Uncertainty calibration and coverage, where probabilistic estimates are produced.
- Runtime, memory use, and scaling with domain size.

A low aggregate error can conceal localised errors. Report spatial distributions and failure cases, not only a single score.

## 10. Repository structure

```text
PHI-FLOW/
├── README.md
├── CITATION.cff
├── LICENSE-STATUS.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── .gitignore
├── .editorconfig
├── requirements.txt
├── docs/
│   ├── research-objectives.md
│   ├── scientific-foundations.md
│   ├── system-architecture.md
│   ├── data-governance.md
│   ├── verification-and-validation.md
│   └── roadmap.md
├── data/
│   └── README.md
├── geometry/
│   └── README.md
├── cfd/
│   └── README.md
├── src/
│   └── README.md
├── experiments/
│   └── README.md
├── models/
│   └── README.md
├── results/
│   └── README.md
└── tests/
    └── README.md
```

## 11. Reproducibility and scientific integrity

Each published experiment should identify:

- Geometry and mesh version.
- CFD solver, version, and numerical settings.
- Fluid properties and atmospheric assumptions.
- Boundary and initial conditions.
- Convergence criteria and residual history.
- Sensor locations, sampling frequency, and noise assumptions.
- Reconstruction method and hyperparameters.
- Reference data used for evaluation.
- Uncertainty method and limitations.
- Hardware and runtime where computational performance is reported.

Simulation-generated sensor observations are synthetic measurements. They are useful for controlled algorithm evaluation but do not replace independent sensor or field validation.

## 12. Verification and validation strategy

### Verification

- Mesh quality and mesh-sensitivity studies.
- Solver convergence and residual checks.
- Conservation and continuity diagnostics.
- Boundary-condition and unit checks.
- Reproducibility across clean runs.
- Tests for sensor sampling and reconstruction code.

### Validation

Where suitable independent evidence exists:
- Compare CFD against published benchmark cases.
- Compare selected configurations with wind-tunnel measurements.
- Compare reconstructed fields against independent measurement locations.
- Evaluate performance on geometries and conditions excluded from model development.
- Document uncertainty and discrepancies.

A reconstruction evaluated only against the same simulation from which it was sampled is a controlled numerical experiment, not field validation.

## 13. Roadmap

### Phase 1 — Problem definition
- [ ] Review urban aerodynamics and UAM flow-safety literature.
- [ ] Select a tractable idealised urban geometry.
- [ ] Define flow regime and boundary-condition assumptions.
- [ ] Document target flow variables and evaluation criteria.

### Phase 2 — CFD baseline
- [ ] Prepare geometry and computational domain.
- [ ] Establish atmospheric inflow conditions.
- [ ] Run baseline CFD cases.
- [ ] Assess mesh and numerical sensitivity.
- [ ] Export reference flow fields reproducibly.

### Phase 3 — Virtual sensing and baseline reconstruction
- [ ] Define sensor layouts and sampling strategy.
- [ ] Generate synthetic sparse observations.
- [ ] Implement interpolation baselines.
- [ ] Quantify error versus sensor density and placement.

### Phase 4 — Advanced reconstruction
- [ ] Evaluate POD/DMD or other reduced-order methods.
- [ ] Explore data assimilation.
- [ ] Benchmark physics-informed methods against baselines.
- [ ] Quantify uncertainty and out-of-distribution behaviour.

### Phase 5 — Independent validation pathway
- [ ] Identify relevant public benchmark or wind-tunnel datasets.
- [ ] Define comparison methodology.
- [ ] Evaluate generalisation to independent cases.
- [ ] Document limitations before discussing potential safety applications.

## 14. Contributing

Contributions are welcome in CFD case preparation, urban geometry, atmospheric modelling, virtual sensing, reconstruction algorithms, verification, visualisation, and scientific documentation.

Before submitting a contribution:

1. Explain the research purpose.
2. State geometry, flow assumptions, and boundary conditions.
3. Include units and reproducible settings.
4. Provide tests or benchmark comparisons.
5. Distinguish simulated evidence from independent validation.

See [CONTRIBUTING.md](CONTRIBUTING.md).

## 15. About PHI Lab

**PHI Lab — Physics Hybrid Integrity Lab** is an engineering research organisation working at the intersection of physics-based modelling, intelligent systems, simulation, and deployment-oriented engineering, pioneering Digital Intelligent Maintenance for Aircraft Systems in Africa.

The lab's research approach emphasises component- and problem-specific architectures, validation on appropriate engineering testbeds, and transparent evidence of technical readiness.

- Website / research profile: https://smbello.vercel.app
- GitHub: https://github.com/Sm-bello

## 16. Safety and use disclaimer

PHI-FLOW is a research project. Its outputs are not approved for aircraft control, flight planning, operational wind warnings, or safety-critical decision-making. Any future operational application would require independent validation, safety assessment, and approval by the relevant authorities.

---

*Status: Research framework under development. Update this README as geometry cases, simulations, algorithms, and validation evidence become available.*
