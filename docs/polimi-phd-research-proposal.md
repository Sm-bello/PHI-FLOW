# PhD Research Proposal (Politecnico di Milano Format)

## Title
**Physics-Constrained Virtual Sensing and Calibrated Real-Time Flow Reconstruction Under Unseen Urban Geometries and Sensor Faults for Safe Urban Air Mobility**

- **Candidate:** Mohammed Bello Sani (Physics Hybrid Integrity Lab — PHI Lab)
- **Open Research Repository:** https://github.com/Sm-bello/PHI-FLOW (`v0.2.0`)
- **Primary Discipline:** Aerospace Engineering — Urban Aerodynamics, Data Assimilation, Scientific Machine Learning, Aviation Safety Assurance

---

## 1. Central Research Question & Scientific Novelty *(Why This Is a PhD, Not Just a Platform)*

> **Core Thesis Question:** *Can a physics-constrained reconstruction operator generalize across unseen urban geometries and realistic sensor-fault patterns — with calibrated, real-time uncertainty bounds — well enough to support a traceable advisory safety argument for Urban Air Mobility (UAM) operations?*

### Why Existing Literature Falls Short
1. **Per-geometry memorization:** Current urban-wind PINNs and reduced-order models (POD/DMD/SHRED) fit fixed domains and narrow wind sectors. They fail or violate wall boundaries on unseen city blocks and oblique winds.
2. **Inverse crime & optimistic sensors:** Most benchmarks split time steps from a single simulation and assume dense, noiseless, fault-free probes — ignoring stuck-at faults, drift, asynchronous sampling, and wind-tunnel discrepancy.
3. **Silent overconfidence under faults:** Deterministic neural networks and plain Bayesian ROMs produce dangerously narrow uncertainty bounds when unmodeled sensor faults enter the stream. In our own reproducible foundation benchmark (`PHI-FLOW v0.1.0`, synthetic analytical canonical wake, 16 sensors), thin-plate-spline RBF diverged to **17.2 m/s wake RMSE** while still reporting `VALID`, and even speed-MAD-gated Gappy POD remained overconfident (**39.2% coverage vs. 95% nominal** `PICP@95`) under two stuck-at-zero + two spike sensors.
4. **Disconnected assurance boundary:** High-fidelity eVTOL wake CFD runs strictly forward (non-real-time), while ML demos rarely distinguish advisory situational awareness from flight-critical certification (`EASA SC-VTOL-01`, `DO-178C`, `EUROCAE ED-324 / SAE ARP6983`).

### Specific Original Contributions
1. **Geometry-Conditioned Physics-Constrained Reconstruction Operator + Latent Assimilation:** Fusing Signed Distance Field (SDF)-conditioned neural operators with latent-space sequential data assimilation and explicit continuity/boundary projection to achieve zero-shot/few-shot generalization across unseen building layouts.
2. **Fault-Aware Calibrated Real-Time Uncertainty Quantification:** Combining physics-prior innovation-residual gating (Huber-IRLS / modal consistency) with split-conformal prediction and explicit `VALID / DEGRADED / ABSTAIN` safety flags — maintaining nominal coverage under both in-distribution noise and unmodeled sensor faults at `< 50–250 ms` tactical latency.
3. **Independent Multi-Tier Validation Protocol:** Eliminating the inverse crime via strict leave-one-geometry-out (LOGO), leave-one-wind-sector-out (LOWSO), cross-fidelity (RANS → IDDES/WMLES), and blind wind-tunnel evaluation (`AIJ`, `CEDVAL`, `COST 732 / MUST`).
4. **Traceable Advisory Assurance Case:** Mapping runtime validity flags, OOD abstention, and bounded worst-case execution time (WCET) onto a Goal Structuring Notation (GSN) argument aligned with `ED-324 / ARP6983` for advisory (non-inner-loop) UAM operations.

---

## 2. State-of-the-Art Positioning

- **Direct Polimi / RMIT Anchor (UAM Microscale Wind):** Nithya, D. S., Monteleone, F., Quaranta, G., Liang, M., & Muscarello, V. (*Drones*, 2025, 9, 863, `10.3390/drones9120863`) introduce a WRF-coupled Stochastic Microscale Wind Model (`QUIC-URB` + `TurbSim`) validated on Meng & Hibi (1998, 1:1:2 isolated building), Taymourtash (2022, Polimi PhD thesis), and Xie/Coceal/Castro (2019, 64-building LES). Critically, Section 5 explicitly identifies **five gaps PHI-FLOW addresses directly**: (1) rigorous UQ/variability bounds (p. 24), (2) closed-source `QUIC-URB` license dependency (p. 6), (3) lateral & oblique-wind wake bias (>30% MRE / up to 3 m/s RMSE), (4) absence of live sparse-sensor assimilation (forward runtime ~1.5–6 h), and (5) cautious readiness gating before ML coupling (p. 23).
- **Urban CFD Validation:** COST 732 (Franke et al., 2007), AIJ Guidelines (Tominaga et al., 2008), Blocken (2015), CEDVAL (Univ. of Hamburg), and the open staggered-urban LES dataset of Xie, Coceal & Castro (2019).
- **Sparse Sensing & ROM:** Gappy POD (Everson & Sirovich, 1995), QR-pivoting optimal placement (Manohar et al., 2018), SHRED (Williams, Zahn & Kutz, 2024).
- **Physics-Informed ML & Operators:** PINNs (Raissi et al., 2019), FNO (Li et al., 2021), DeepONet (Lu et al., 2021), PINO (Li et al., 2024), spatial-block SDF-conditioned urban FNO (Chen et al., 2025).
- **Data Assimilation & UQ:** EnKF (Evensen, 2003), Conformal Prediction (Angelopoulos & Bates, 2023).
- **Differentiable Solvers & Assurance:** `JAX-Fluids` (Bezgin et al., 2023), `ΦFlow`, `EASA SC-VTOL-01`, `EASA AI Roadmap 2.0`, `EUROCAE ED-324 / SAE ARP6983`.

---

## 3. Methodology — The `PHI-FLOW` Experimental Vehicle

The software platform is strictly the **reproducible experimental vehicle** serving the research questions — built as a headless scientific core (`phi-flow-core`), a thin service API (`phi-flow-api`), and decoupled visualization/integration faces (`CesiumJS`/web console, optional `Setuav Studio` plugin).

### Governing Equations & Turbulence Hierarchy
Incompressible 3D Navier–Stokes (ENU SI coordinates, optional Boussinesq buoyancy & actuator-disk/line source in Year 3):
$$\nabla \cdot \mathbf{u} = 0, \qquad \frac{\partial \mathbf{u}}{\partial t} + (\mathbf{u}\cdot\nabla)\mathbf{u} = -\frac{1}{\rho}\nabla p + \nu \nabla^2 \mathbf{u} + \mathbf{f}_{\text{ext}}$$
Turbulence closure selection follows a **validation-dependent hierarchy** (not blindly escalating to LES): steady RANS (`kOmegaSST`, Richards–Hoxey ABL) for canonical baselines and geometry sweeps; IDDES/WMLES on HPC solely where transient shear layers, gust spectra, or wake separation require eddy resolution.

### Preliminary Evidence Already Completed (`PHI-FLOW v0.1.0 → v0.2.0`)
- Formalized **6 versioned data contracts** (`CoordinateFrame` ENU↔WGS84, `FlowField`, `SensorNetwork`/`Observation`, `ReconstructionResult`, `ValidationReport`, REST API).
- Built reproducible, unit-tested Python engine (`contracts`, `geometry` with exact 3D SDF & watertight STL export, `sensors` with QR-pivoting & fault injection, `reconstruction` with IDW, RBF, GP, Gappy POD, and fault-aware Huber-IRLS + split-conformal Gappy POD, `validation`, `exposure`).
- Created **and ran** a complete OpenFOAM v2406 canonical isolated-building RANS template (`simpleFoam`, `kOmegaSST`, Richards–Hoxey ABL with `d=0`, `nutkRoughWallFunction` `Ks=10.0 m`): converged in **306 iterations** (`50,056` cells, `Mesh OK.`, continuity error `3.2e-10`), resolving a **`−1.05 m/s`** leeward recirculation cavity (`1.125 m/s` centerline RMSE vs the simplified analytical baseline — explicitly quantifying the analytical-to-RANS gap!).
- Demonstrated the **silent-overconfidence failure mode** under stuck-at-zero + spike sensor corruption on withheld fluid evaluation points (`v0.1.0`), and validated an initial **Huber-IRLS + innovation-gating + split-conformal** prototype (`v0.2.0`): under simultaneous 2 stuck-at-zero + 2 `+15 m/s` spike faults (`N=16`, synthetic analytical baseline), `gappy_pod_fault_aware` cut global RMSE from **1.764 → 0.207 m/s**, wake RMSE from **2.727 → 0.275 m/s**, improved `PICP@95` from **0.329 → 0.977**, lowered NLL from **+28.2 → −1.165**, and flagged `DEGRADED` in **10.2 ms** (single-run CPU wall time; see measured latency percentiles table in `results/cfd_lodo_v03/report.md`).

---

## 4. Three-Year Research Plan & Kill-Criteria

| Year | Core Question | Work Packages | Key Quantitative Targets | Kill-Criterion / Pivot |
|---|---|---|---|---|
| **Year 1** | Can sparse, noisy measurements reconstruct unsteady urban canyon flow, and which physics constraints give the highest gain per unit cost? | Validate OpenFOAM canonical cases vs `AIJ`/`CEDVAL`/`MUST`; physics-constraint ablation ($\mathcal{L}_{\text{div}}$, $\mathcal{L}_{\text{BC}}$, $\mathcal{L}_{\text{mom}}$, hard projection); sensor observability (QR vs practical rooftop/façade). | NRMSE `< 15%` ID vs wind-tunnel; `PICP@95` within `±3%` under clean/dropout noise; RANS error audit vs `AIJ`. | If vanilla PINN fails to beat regularized ROM + projection by `≥ 10%` RMSE, drop standalone PINN and focus strictly on hybrid Operator + DA. |
| **Year 2** | Does an SDF-conditioned operator + latent EnKF generalize across unseen geometries and sensor faults with calibrated real-time edge latency? | Multi-geometry CFD library (HPC allocation); LOGO & LOWSO hold-out tests; fault-aware Huber-IRLS/EnKF + split-conformal UQ; ONNX/TensorRT edge latency profiling (p50/p99/p99.9). | OOD NRMSE `< 25%`; OOD/fault `AUROC > 0.80`; `p99 < 250 ms` including UQ on embedded edge hardware. | If zero-shot unseen-geometry NRMSE `> 30%`, pivot to **few-shot test-time adaptation** (local calibration from live sensors) and report the generalization bound honestly. |
| **Year 3** | Does calibrated virtual sensing detect hazards earlier and more reliably than single-mast baselines, and what certification argument does it support? | Fixed-wing then lift+cruise eVTOL kinematic/sectional exposure in flight simulation; transient gust lead-time benchmark (POD/FAR); blind wind-tunnel / field dataset transfer; `ED-324 / ARP6983` GSN assurance case. | `≥ 20%` hazard F1 improvement or FAR cut with `≥ 2 s` lead time; honest Sim2Real gap report; complete traceable GSN for **advisory** tier only. | Never claim DAL A/B flight-critical control readiness without regulatory certification evidence; downgrade claims to decision-support feasibility if data are limited. |

---

## 5. Expected Publications & Deliverables
1. *Physics of Fluids* / *J. Wind Eng. Ind. Aerodyn.* — Sensor observability & physics-constraint ablations for sparse urban wind reconstruction.
2. *Journal of Computational Physics* / *CMAME* — Geometry-generalizing SDF-conditioned operator + fault-aware conformal latent assimilation under sensor corruption.
3. *AIAA Journal of Air Transportation* / *Aerospace Science & Technology* — Calibrated advisory gust-hazard alerting & `ED-324`-aligned assurance boundaries for UAM vertiports.
4. *Scientific Data* (open benchmark) — Reproducible `PHI-FLOW` sparse urban reconstruction & fault-injection dataset (`Sm-bello/PHI-FLOW`).

---

## 6. Compute Feasibility & Resource Plan
- **Zero personal cloud expenditure required for Year 1:** Canonical RANS (`OpenFOAM v2406` via WSL2), ROM/DA/conformal baselines, and unit benchmarks run on a 16 GB RAM CPU workstation, supplemented by open `AIJ`/`CEDVAL`/`COST 732` datasets and free Colab/Kaggle GPUs for early neural-operator prototyping.
- **Years 2–3 HPC target:** University/institutional HPC allocations (e.g., **Politecnico di Milano / CINECA / EuroHPC**) strictly for multi-geometry IDDES/WMLES libraries and 3D operator training.

---

## 7. Key References
- Angelopoulos, A. N., & Bates, S. (2023). *Conformal Prediction: A Gentle Introduction*. Foundations and Trends in ML.
- Bezgin, D. A., Buhendwa, A. B., & Adams, N. A. (2023). JAX-Fluids. *Computer Physics Communications*, 282, 108527.
- Blocken, B. (2015). CFD for urban physics. *Building and Environment*, 91, 219–245.
- EUROCAE ED-324 / SAE ARP6983. *Process Standard for Development and Certification/Approval of Aeronautical Safety-Related Products Implementing AI*.
- EASA (2019–2024). *SC-VTOL-01* & *AI Roadmap 2.0*.
- Evensen, G. (2003). The Ensemble Kalman Filter. *Ocean Dynamics*, 53, 343–367.
- Everson, R., & Sirovich, L. (1995). Karhunen–Loève procedure for gappy data. *J. Opt. Soc. Am. A*, 12(8), 1657–1664.
- Franke, J., et al. (2007). *COST Action 732 Best Practice Guideline for CFD Simulation of Flows in the Urban Environment*.
- Li, Z., et al. (2021). Fourier Neural Operator for Parametric PDEs. *ICLR*.
- Li, Z., et al. (2024). Physics-Informed Neural Operator. *ACM/JMS J. Data Sci.*
- Lu, L., et al. (2021). Learning nonlinear operators via DeepONet. *Nature Machine Intelligence*, 3, 218–229.
- Manohar, K., et al. (2018). Data-driven sparse sensor placement for reconstruction. *IEEE Control Systems Magazine*, 38(3), 63–86.
- Raissi, M., Perdikaris, P., & Karniadakis, G. E. (2019). Physics-informed neural networks. *J. Comput. Phys.*, 378, 686–707.
- Tominaga, Y., et al. (2008). AIJ guidelines for pedestrian wind environment. *J. Wind Eng. Ind. Aerodyn.*, 96, 1749–1761.
- Williams, J. P., Zahn, O., & Kutz, J. N. (2024). Sensing with shallow recurrent decoder networks (SHRED). *Proc. R. Soc. A*.
