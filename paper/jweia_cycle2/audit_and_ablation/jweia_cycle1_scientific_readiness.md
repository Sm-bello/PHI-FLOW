# PHI-FLOW — JWEIA Cycle 1: Scientific Readiness Package

> **Target journal:** *Journal of Wind Engineering and Industrial Aerodynamics* (JWEIA), Full Length Article  
> **Working title:** *Fault-Aware Sparse Reconstruction of Urban Wind Fields with Regional Uncertainty Calibration*  
> **Author / Affiliation:** Mohammed Bello Sani, Physics Hybrid Integrity Lab, Nigeria  
> **Evidence baseline:** `PHI-FLOW v0.4.0` (git tag `v0.4.0`, commit `112faeb`, **repository untouched**)  
> **Approval gate:** **Cycle 1 (Scientific Readiness).** No LaTeX typesetting, no Zenodo deposit/DOI, no GitHub release, and no submission have been performed.

---

## 1. Evidence Audit & Ledger (`v0.4.0`, commit `112faeb`)

Every entry below was inspected directly from `git show v0.4.0:<path>` (not from the experimental `exp/abuja-cbd-v0.5` branch). Entries are separated into **VERIFIED**, **REPORTED**, **INTERPRETATION**, and **UNRESOLVED**.

### 1.1 Six Critical Audit Findings (Read Before Writing Any Claim)

1. **Four-way confound in `v0.3.0 → v0.4.0` ablation (`experiments/run_v04_comparison.py`, `src/phi_flow/reconstruction.py`):**
   - `v03_scalar_fixed` vs. `v04_regional_cal` changed **four** mechanisms simultaneously:
     1. *Conformal scaling:* scalar (`calibrate_conformal`, 1 draw) vs. region-conditional (`calibrate_regional_and_threshold`, **10 repeated noisy draws** of the same single calibration direction).
     2. *Innovation threshold (`innov_thresh`):* fixed `3.200` vs. calibrated `12.375` (`clip(1.10 × q_0.99, max(prev_thr, 3.2), 14.0)`).
     3. *System downgrade threshold (`min_flagged_for_degraded`):* `1` vs. `2`.
     4. *Hidden `ABSTAIN` rule change* (`reconstruction.py`, `adaptive_mult >= 2.2 and self.regional_scales_ is None`): the inflation-based `ABSTAIN` trigger is **disabled** whenever `regional_scales_` is active.
   - **Consequence:** Causal claims attributing false-alarm reduction, wake coverage gains, or RMSE degradation to *regional calibration alone* are **invalid** until a controlled factorial ablation separates these factors.

2. **RMSE regression cannot come from regional conformal scaling:**
   - In `FaultAwareGappyPODReconstructor.reconstruct()`, `regional_scales_` modifies **only** posterior variance (`var_vec` → `sigma_u/v/w`), never the velocity estimate (`a_final` → `u_hat/v_hat/w_hat`).
   - Therefore, the LODO RMSE increase (`1.272 → 1.533 m/s`, `+0.261 m/s`) and MC RMSE increase (`0.954 → 1.017 m/s`) are almost certainly driven by raising `innov_thresh` from `3.2` to `12.375` (retaining discrepant sensors during out-of-angle refitting), **not** by regional uncertainty scaling.

3. **Exchangeability & spatial pseudo-replication in conformal calibration:**
   - `run_v04_comparison.py` passes `cal_fields_rep = [cal_ff] * 10` (10 noisy sensor draws of **one** held-out CFD direction) and computes the conformal quantile over all `6,303 × 3 = 18,909` voxel-components per draw (`n ≈ 189,090` pooled scalars).
   - Spatially adjacent voxel errors on a single CFD flow field are strongly dependent, and repeated noisy draws do not create independent wind regimes. The true exchangeable unit is the *wind direction* (`n_cal_dir = 1`).
   - **Consequence:** Standard finite-sample split-conformal coverage guarantees [12, 13] **do not strictly apply**. The manuscript must term this **empirical region-stratified conformal-style scale calibration** (citing non-exchangeable conformal theory [14]) and must **never** claim formal distribution-free guarantees.

4. **Calibration-vs-evaluation region-partition mismatch:**
   - `calibrate_regional_and_threshold()` assigns voxels to `q25` / `mid` / `q75` using **predicted speed** `speed_hat` (no test truth leakage — good practice).
   - `compute_region_coverage()` (`validation.py`) assigns voxels to `q25` / `mid` / `q75` using **true speed** `truth.speed`.
   - Under large angle extrapolation, wake voxels misclassified as `mid_shear_layer` receive the smaller shear scale (`~2.6` vs. wake `~10.5`), partially explaining why LODO wake coverage rose to `0.899` rather than `0.950`.

5. **Mechanical cause of `stuck_last` TPR collapse (`93% → 0.0%`):**
   - In `run_v04_comparison.py`, `stuck_last` injects `last_values = sample_virtual_sensors(mc_cal, ns, ...)` — readings from the **exact `cal` direction (`60°`)** while testing on `45°`.
   - Because `innov_thresh = 12.375` was calibrated on fault-free `60°` innovations relative to the POD fit, a `stuck_last` reading from `60°` falls **inside** the spatial threshold by construction. A purely spatial innovation gate cannot detect stale readings from a physically plausible adjacent wind angle; a temporal persistence (`du/dt == 0`) check is required.

6. **Documentation / cross-run discrepancies caught in `v0.4.0`:**
   - **Iteration count typo:** `docs/preliminary-results-facts.md` states `dir_0` final residual at `iter 430`, whereas `results/openfoam_multidir/quadrant/dir_0/log.simpleFoam.stage2` ends at **`Time = 550`** (100 stage-1 + 450 stage-2 iterations); `dir_45` ends at `Time = 450`.
   - **`v0.3.0` vs. `v0.4.0` MC-200 baseline mismatch:** In `cfd_lodo_v03/report.md`, `gappy_pod_fault_aware` MC-200 `PICP@95` is **`0.976`** (`raw_conformal_scale_mc = 3.961`), whereas in `cfd_v04_ablation/metrics.json`, `v03_scalar_fixed` MC-200 `PICP@95` is **`0.943`** (`raw_scalar_scale = 4.336`, calibrated using `rooftop_perimeter` `seed=0` vs. `v0.3.0`'s calibration sensor layout). Both baselines must **not** be mixed in one table.
   - **GCI refinement ratio & mesh hierarchy:** `experiments/analyze_gci.py` uses `r21 = 1.224` and `r32 = 1.589` (non-uniform), clips `p_obs` to `[0.5, 2.0]` via `abs(log(e32/e21))/log(r21)` (using `r21` alone rather than solving the non-uniform-ratio implicit equation [10]), **and** `gci_coarse` (`13,152` cells) lacked `wake_level=1` present in `gci_medium` (`52,744`) and `gci_fine` (`96,672`). Thus `GCI_fine = 0.72%` is **indicative of med→fine stability only**, not a rigorous three-mesh asymptotic GCI.
   - **Abuja `v0.4.0` geometry note:** `v0.4.0` includes `geometry/abuja_cbd/` (7 `way["building"]` footprints, `0%` height tags), but no CFD run exists on the `v0.4.0` tag. *(The later exploratory Abuja CBD run lives separately on `exp/abuja-cbd-v0.5`, commit `e787dd8`.)*

### 1.2 Structured Evidence Ledger

| ID | Category | Claim / Datum | Source / Traceability in `v0.4.0` |
|---|---|---|---|
| E1 | **VERIFIED** | MIT license, CI workflow (`.github/workflows/tests.yml`), `pyproject.toml` v0.4.0, pure-Python core (`numpy`, `scipy`, `scikit-learn`, `matplotlib`, `pyyaml`). | `LICENSE`, `LICENSE-STATUS.md`, `pyproject.toml` |
| E2 | **VERIFIED** | Isolated 1:1:2 prism (`10 × 10 × 20 m`), square domain `[-100,100]² × [0,100] m`, `52,744` cells, `checkMesh` OK (`max non-ortho 34.32°`, `max skew 2.03`), dynamic per-face inlet/outlet BCs, `realizableKE`, `libatmosphericModels.so`, Richards–Hoxey ABL (`Uref=8 m/s` at `Zref=20 m`, `z0=0.05 m`, `Cs=1.0`, `Ks=0.49 m`). | `cfd/cases/aij_multidir/`, `results/openfoam_multidir/quadrant/log.checkMesh`, `run_quadrant.sh` |
| E3 | **VERIFIED** | 7 wind directions (`0°, 15°, 30°, 45°, 60°, 75°, 90°`) exported to `(23,23,12) = 6,348` ENU grid pts (`6,303` fluid, `45` solid masked); `dir_0` `Time=550` (`p_init=1.54e-3`, `k_init=9.07e-5`, `eps_init=1.79e-5`); `dir_45` `Time=450` (`p_init=2.43e-2`, `k_init=1.62e-3`, `eps_init=4.57e-4`). | `results/openfoam_multidir/quadrant/dir_*/log.simpleFoam.stage2`, `enu_grid_3d_k_p_U.csv` |
| E4 | **VERIFIED** | Zero trailing `bounding k`/`bounding epsilon` messages across final 200 lines of stage 2; high-`y+` rough wall-function regime (ground avg `46.7–47.0k`, building avg `25.9–29.0k`); 4-fold symmetry agreement `0.01%` on ground `y+`. | `results/openfoam_multidir/quadrant/dir_*/log.yPlus.real`, `docs/preliminary-results-facts.md` |
| E5 | **VERIFIED** | LODO 3-way split (`fit ≠ cal ≠ test`, `assert_no_snapshot_leakage`) with `N=16` `rooftop_perimeter`, `σ=0.25 m/s`, `n_modes=4`, `ridge=0.15`: `idw` RMSE `1.991 [1.914,2.080]`, `rbf` `3.207 [2.597,3.759]`, `gp` `2.031 [1.886,2.168]` (`958/1451 ms`), `gappy_pod` `1.289 [0.914,1.814]` (`PICP@95=0.451`), `fa_pod v03` `1.272 [0.865,1.857]` (`PICP@95=0.943`, wake `0.848`, `MPIW=1.457`, `12.2/16.3 ms`). | `experiments/run_phase1_phase2_phase3.py`, `results/cfd_lodo_v03/report.md` |
| E6 | **VERIFIED** | `v0.4.0` vs. `v0.3.0` ablation numbers (`cfd_v04_ablation/metrics.json`): LODO RMSE `1.272 → 1.533`, marginal PICP `0.943 → 0.942`, wake q25 `0.848 → 0.899`, shear `0.965 → 0.949`, freestream `0.995 → 0.970`, MPIW `1.457 → 1.826`; MC-200 fault-free (`dir=45°`): `innov_thresh` `3.200 → 12.375`, sensor FAR `10.2% → 1.2%`, downgrade `76.0% → 1.0%`, wake q25 `0.851 → 0.941`; TPR (50 trials, mag `4 m/s` where applicable): `stuck_zero 100→89%`, `stuck_last 93→0%`, `spike 100→97%`, `drift 100→90%`, `bias 99→92%`, `misplaced 65→20%`. | `experiments/run_v04_comparison.py`, `results/cfd_v04_ablation/metrics.json` |
| E7 | **VERIFIED** | `v0.4.0` `calibrate_regional_and_threshold()` resets `self.innov_thresh = 1e6` during calibration (no rejection) and disables `ABSTAIN` inflation trigger at inference when `regional_scales_` is not `None`. | `src/phi_flow/reconstruction.py` |
| E8 | **VERIFIED** | GCI script computes `r21=1.224, r32=1.589`, `e21=0.29%`, `e32=37.31%`, `p_used=2.0` (clipped), `GCI_fine=0.72%`; coarse `13,152` lacked `wake_level=1`, med `52,744` & fine `96,672` had `wake_level=1`; med→fine centerline RMS `0.0734 m/s`. | `experiments/analyze_gci.py`, `results/openfoam_multidir/gci_summary/gci_metrics.json` |
| E9 | **REPORTED** | Test suite `11 passed, 4 warnings` (`v0.4.0` commit message); `v0.3.0` documented `10 passed, 4 warnings`. Not re-executed inside this read-only audit. | Git commit `112faeb`, `docs/preliminary-results-facts.md` |
| E10 | **REPORTED** | `docs/preliminary-results-facts.md` lists `dir_0` iter `430` (log actually ends at `550`); `v0.3.0` vs. `v0.4.0` MC-200 `PICP@95` differs (`0.976` vs. `0.943`) due to calibration layout/seed difference. | Cross-checked against `log.simpleFoam.stage2` & `metrics.json` |
| E11 | **INTERPRETATION** | Higher `innov_thresh` (`12.375` vs. `3.2`) likely explains **both** the FAR drop (`76% → 1%`), the TPR loss (`stuck_last 93% → 0%`, `misplaced 65% → 20%`), **and** the RMSE increase (`1.272 → 1.533 m/s`). | Requires factorial ablation (Section 5) before asserting causality. |
| E12 | **INTERPRETATION** | Regional scaling (`wake ~10.5`, `shear ~2.6`, `freestream ~1.8`) reallocates interval width from over-covered freestream (`0.995`) toward under-covered wake (`0.848 → 0.899` LODO; `0.851 → 0.941` MC). | Plausible; must isolate from `innov_thresh` and test `pred_spd` vs. `true_spd` mismatch. |
| E13 | **UNRESOLVED** | **No experimental wind-tunnel validation** (raw AIJ Case A / Meng & Hibi 1998 [4] or CEDVAL station CSVs not yet ingested; FAC2 / hit rate uncomputed). | Absent measurement CSVs in `v0.4.0`. |
| E14 | **UNRESOLVED** | **Confounded `v0.3.0 → v0.4.0` ablation** (4 simultaneous changes). | See Experiment Plan A1–A8 (Section 5). |
| E15 | **UNRESOLVED** | **Single isolated-building geometry & steady RANS only** (no cross-geometry test, no LES/DES, no unsteady gusts, no rotor-wake coupling). Oblique `15°–75°` residuals (`p_init = 0.024–0.030`) did not reach `1e-4`. | `v0.4.0` scope limit. |
| E16 | **UNRESOLVED** | **Conformal exchangeability assumption violated** by 10× repeated draws of 1 direction and correlated voxels. | Requires theoretical caveat + direction-level evaluation. |

---

## 2. Scientific Storyline & Engineering Core (Phase 2)

### 2.1 JWEIA Framing Discipline

| Weak framing (avoid) | Defensible JWEIA framing (adopt) |
|---|---|
| "We propose a novel AI framework for urban wind." | "We investigate the reliability of sparse urban wind-field reconstruction under measurement noise, sensor faults, and unseen wind directions." |
| "Regional conformal prediction guarantees 95% coverage." | "We evaluate empirical region-stratified scale calibration against scalar calibration to test whether spatially varying uncertainty better captures leeward-wake errors, noting exchangeability limits." |
| "Our fault detector eliminates false alarms." | "We quantify the false-alarm versus fault-detection sensitivity trade-off across seven fault modes, exposing regimes where purely spatial innovation screening fails (e.g., stale adjacent-angle readings)." |
| "Ready for safe UAM / eVTOL operations." | "These canonical RANS findings motivate future wind-tunnel-validated and unsteady investigations toward reliable urban wind awareness for low-altitude operations." |

### 2.2 Central Research Question & Hypotheses
- **Central RQ:** *Can region-conditional uncertainty calibration and fault-aware sensor screening improve the reliability of sparse urban wind-field reconstruction across unseen wind directions, and what accuracy, interval-width, and fault-detection trade-offs result?*
- **H1 (Spatial heterogeneity of uncertainty):** Scalar residual-based uncertainty scaling masks systematic under-coverage in separated leeward wakes while over-covering freestream regions; stratifying calibration scales by predicted flow regime reallocates interval width toward wakes without expanding freestream conservatism.
- **H2 (Threshold–sensitivity trade-off):** Calibrating the spatial innovation threshold from held-out fault-free residuals substantially reduces unnecessary sensor flags and system-level downgrades, but monotonically lowers detection sensitivity to subtle bias, drift, misplaced, and stale-value faults—and can degrade reconstruction RMSE when discrepant sensors remain in the modal refit.
- **H3 (Identifiability limit of spatial screening):** Faults whose readings lie within the plausible envelope of adjacent wind regimes (`stuck_last`, low-magnitude `bias`/`drift`) are fundamentally unidentifiable from a single-timestep spatial modal prior, motivating temporal persistence checks.
- **H4 (Reliability–accuracy decoupling):** Global velocity RMSE alone does not predict operational trustworthiness; two reconstructions with near-identical RMSE can exhibit sharply different wake coverage (`0.451` vs. `0.943` marginal; `0.848` vs. `0.899` wake) and false-alarm rates (`76%` vs. `1%`).

### 2.3 Engineering Contributions (Original Research Article, *not* Software Paper)
1. A **reliability-centered evaluation protocol** for sparse urban wind reconstruction separating *accuracy* (global/regional RMSE), *calibration* (marginal and region-conditional coverage, MPIW, reliability diagrams), *fault robustness* (7 fault modes including hard drift/bias/misplaced/stale), and *system-level usability* (sensor FAR, unnecessary downgrade rate, measured latency).
2. A **controlled empirical dissection** (pending the unconfounded factorial ablation in Section 5) of region-conditional uncertainty calibration vs. scalar scaling, and calibrated vs. fixed spatial innovation gating, inside a Huber-IRLS Gappy POD estimator across leave-one-direction-out CFD fields.
3. An **explicit characterization of failure modes**—specifically wake mis-stratification under predicted-speed quantiles, stale-sensor blindness under spatial gating, and exchangeability limits of voxel-level conformal calibration—framing concrete requirements before wind-tunnel or field deployment.

---

## 3. Traceable Methodology Blueprint (Phase 3)

| Stage | Mathematical / Physical Specification | `v0.4.0` Code Traceability |
|---|---|---|
| **Physical reference environment** | Steady incompressible RANS, `realizableKE` [5], neutral Richards–Hoxey ABL inlet [2] (`U_ref=8.0 m/s` at `Z_ref=20 m`, `z_0=0.05 m`, `d=0 m`, `C_s=1.0`, `K_s=0.49 m ≤ z_p` per Blocken et al. [3]). Isolated `1:1:2` prism (`10×10×20 m`) in `[-100,100]²×[0,100] m` (`52,744` cells). 7 directions `θ ∈ {0°,15°,…,90°}`. Sampled to `(23,23,12)` ENU grid (`6,303` fluid, `45` solid masked). | `cfd/cases/aij_multidir/run_quadrant.sh`, `write_cloud_points.py`, `src/phi_flow/reference.py` |
| **Virtual sensor & fault model** | `N=16` probes (`rooftop_perimeter` for LODO, `random` for 200-seed MC). Gaussian noise `σ=0.25 m/s` per component. 7 fault modes (`dropout`, `stuck_zero`, `stuck_last`, `spike`, `drift`, `bias`, `misplaced`). | `src/phi_flow/sensors.py` (`place_sensors`, `sample_virtual_sensors`, `inject_typed_faults`) |
| **Gappy POD baseline** | Snapshot SVD on `N_fit = 5` directions (excluding both `cal` and `test`); truncated rank `r = 4`, mean `ū`, modes `Φ ∈ ℝ^{3n_f × r}`, truncation residual variance `σ²_trunc`. Hard leakage guard checks both `case_id` and `allclose` velocities. | `src/phi_flow/reconstruction.py` (`GappyPODReconstructor.fit`), `validation.py` (`assert_no_snapshot_leakage`) |
| **Fault-aware Huber-IRLS + gating** | (1) 10-iter Huber-IRLS (`δ=1.5`) weighted modal fit solving `(Φ_s^T W Φ_s + Λ) a = Φ_s^T W (y_s - ū_s)` with Bayesian ridge `Λ = diag(λ σ²_obs / s²_k)`, `λ=0.15`. (2) Per-sensor innovation z-score `z_i = ||r_i||_2 / √(3 σ²_exp,i)` (verify exact normalization in Cycle 2 code box); flag `z_i > τ_z`. (3) Refit ridge-POD strictly on unflagged sensors (with `min_keep = min(n_act, max(3, min(r, n_act)))`). | `src/phi_flow/reconstruction.py` (`FaultAwareGappyPODReconstructor.reconstruct`) |
| **Uncertainty & conformal-style scaling** | Base fluid variance `v_0 = diag(Φ Σ_a Φ^T) + σ²_trunc`. Extra multiplier `m_ext = max(1, med(z_clean)/1.538, 1 + 0.65 n_flag/n_act)`. Scalar mode multiplies `v_0^{1/2}` by `m_ext · s_cal`; regional mode uses `s_reg(x) ∈ {s_wake, s_shear, s_free}` indexed by **predicted** speed quantiles `(q_25, q_75)` calibrated on held-out `cal`. | `reconstruction.py` (`calibrate_conformal`, `calibrate_regional_and_threshold`) |
| **Validity / downgrade logic** | Domain distance/sigma map (`VALID=2`, `DEGRADED=1`, `ABSTAIN=0`), plus fault override: downgrades to `DEGRADED` if `n_flag ≥ min_flagged_for_degraded` or `fault_frac > 0.2`; upgrades to `ABSTAIN` if `fault_frac ≥ 0.5` *(or `adaptive_mult ≥ 2.2` in scalar mode only — confound to fix/ablate!)*. | `reconstruction.py` (`_compute_validity`, lines 768–776) |
| **Evaluation splits & metrics** | Strict 3-way direction split (`fit ≠ cal ≠ test`). Evaluated strictly on withheld fluid nodes (excluding active sensor indices). Metrics: vector RMSE, NRMSE, region RMSE/coverage (`wake_q25`, `shear`, `free_q75`), component-wise `PICP@90/95`, `MPIW@95`, Gaussian NLL, Spearman `(σ, |e|)`, reliability diagram, sensor FAR, system downgrade rate, fault TPR, wall-clock latency (`p50/p95/p99`), bootstrap 95% CIs (`2,000` resamples). | `src/phi_flow/validation.py` (`evaluate_reconstruction`, `compute_region_coverage`, `compute_reliability_diagram`, `bootstrap_summary`) |

*(Audit note: I will verify the exact line for `sensor_z` denominator before typesetting Equation (4) in Cycle 2 so there is zero ambiguity between `√3` and `||·||_2` normalization.)*

---

## 4. Verified Reference Library (Phase 4 — 19 Publisher-Confirmed Records)

All DOIs below were verified via web search against publisher/database records (zero fabricated entries).

### Pillar A — Urban Wind Engineering & CFD
1. **Tominaga, Y., Mochida, A., Yoshie, R., Kataoka, H., Nozu, T., Yoshikawa, M., & Shirasawa, T. (2008).** AIJ guidelines for practical applications of CFD to pedestrian wind environment around buildings. *J. Wind Eng. Ind. Aerodyn.*, 96(10–11), 1749–1761. DOI: `10.1016/j.jweia.2008.02.058`. — *Contribution:* Standard computational domain, blockage, and BC guidelines for building aerodynamics. *Relevance:* Anchors domain sizing and JWEIA best-practice critique of our `5H` domain.
2. **Richards, P. J., & Hoxey, R. P. (1993).** Appropriate boundary conditions for computational wind engineering models using the $k$-$\varepsilon$ turbulence model. *J. Wind Eng. Ind. Aerodyn.*, 46–47, 145–153. DOI: `10.1016/0167-6105(93)90124-7`. — *Contribution:* Equilibrium ABL inlet profiles. *Relevance:* Governing inflow formulation.
3. **Blocken, B., Stathopoulos, T., & Carmeliet, J. (2007).** CFD simulation of the atmospheric boundary layer: wall function problems. *Atmos. Environ.*, 41(2), 238–252. DOI: `10.1016/j.atmosenv.2006.08.019`. — *Contribution:* Roughness consistency ($K_s \le y_p$) to prevent unintended ABL decay. *Relevance:* Explains our `v0.2→v0.3` fix (`Ks=0.49 m ≤ z_p`).
4. **Meng, Y., & Hibi, K. (1998).** Turbulent measurements of the flow field around a high-rise building. *Wind Eng., JAWE*, 76, 55–64. DOI: `10.5359/JAWE.1998.76_55`. — *Contribution:* Canonical 1:1:2 wind-tunnel split-fiber dataset (AIJ Case A). *Relevance:* Defines the missing experimental validation target (E13).
5. **Shih, T.-H., Liou, W. W., Shabbir, A., Yang, Z., & Zhu, J. (1995).** A new $k$-$\epsilon$ eddy viscosity model for high Reynolds number turbulent flows. *Comput. Fluids*, 24(3), 227–238. DOI: `10.1016/0045-7930(94)00032-T`. — *Contribution:* Realizable $k$-$\varepsilon$ closure. *Relevance:* Exact turbulence model in `v0.4.0` runs.
6. **Celik, I. B., Ghia, U., Roache, P. J., Freitas, C. J., Coleman, H., & Raad, P. E. (2008).** Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *J. Fluids Eng.*, 130(7), 078001. DOI: `10.1115/1.2960953`. — *Contribution:* Standard GCI discretization-uncertainty protocol. *Relevance:* Benchmarks our GCI limitation (non-uniform `r` & coarse wake refinement).

### Pillar B — Sparse Sensing, Gappy POD & Urban Wind Reconstruction
7. **Everson, R., & Sirovich, L. (1995).** Karhunen–Loève procedure for gappy data. *J. Opt. Soc. Am. A*, 12(8), 1657–1664. DOI: `10.1364/JOSAA.12.001657`. — *Contribution:* Original Gappy POD reconstruction formulation.
8. **Willcox, K. (2006).** Unsteady flow sensing and estimation via the gappy proper orthogonal decomposition. *Comput. Fluids*, 35(2), 208–226. DOI: `10.1016/j.compfluid.2004.11.006`. — *Contribution:* Sensor selection/conditioning for Gappy POD flow reconstruction.
9. **Manohar, K., Brunton, B. W., Kutz, J. N., & Brunton, S. L. (2018).** Data-driven sparse sensor placement for reconstruction: demonstrating the benefits of exploiting known patterns. *IEEE Control Syst. Mag.*, 38(3), 63–86. DOI: `10.1109/MCS.2018.2810460`. — *Contribution:* QR-pivoting optimal sensor placement (implemented in `sensors.py`).
10. **Zhang, B., Zhou, L., Tse, K. T., Wang, L., Niu, J., & Mak, C. M. (2023).** Extended spectral proper orthogonal decomposition for analysis of correlated surrounding flow structures and wind load components of a building. *J. Wind Eng. Ind. Aerodyn.*, 240, 105512. DOI: `10.1016/j.jweia.2023.105512`. — *Contribution:* Recent JWEIA modal decomposition linking surrounding wind field and building aerodynamics.
11. **Ebert, C., Weiss, J., Uijt de Haag, M., Ruwisch, C., & Silvestre, F. J. (2023).** Trajectory planning in windy urban environment using gappy proper orthogonal decomposition for wind estimates. *AIAA J.*, 61(6), 2640–2651. DOI: `10.2514/1.J062049`. — *Contribution:* Closest prior work using OpenFOAM RANS + Gappy POD from sparse sensors for urban wind/UAM. *Gap we address:* adds fault screening, regional UQ calibration, and false-alarm / downgrade reliability analysis.
12. **Yan, J., Han, Q., Yuan, L., Wang, Z., Guo, Y., Wen, K., Yu, X., Liu, M., & Yang, Y. (2026).** A LiDAR-CFD-wind tunnel integrated framework for urban wind field reconstruction: The SEG Plaza case. *J. Wind Eng. Ind. Aerodyn.*, 269, 106329. DOI: `10.1016/j.jweia.2025.106329`. — *Contribution:* Recent JWEIA urban wind reconstruction fusing LiDAR, CFD, and wind tunnel.
13. **Xin, J., Hu, S., Xu, Y., Xie, Z., & Yang, Y. (2026).** Transient reconstruction of urban wind field via physics-constrained reduced-order data assimilation. *Phys. Fluids*, 38(8), 085126. DOI: `10.1063/5.0340887`. — *Contribution:* Physics-constrained POD-3DVAR assimilation of sparse LiDAR for urban flows.
14. **Nithya, D. S., Monteleone, F., Quaranta, G., Liang, M., & Muscarello, V. (2025).** Development and validation of a custom stochastic microscale wind model for urban air mobility applications. *Drones*, 9(12), 863. DOI: `10.3390/drones9120863`. — *Contribution:* UAM-specific microscale urban wind context.

### Pillar C — Uncertainty Quantification & Conformal Calibration
15. **Vovk, V., Gammerman, A., & Shafer, G. (2005).** *Algorithmic Learning in a Random World*. Springer. DOI: `10.1007/b106715`. — *Contribution:* Foundational conformal & Mondrian (group-conditional) framework.
16. **Lei, J., G'Sell, M., Rinaldo, A., Tibshirani, R. J., & Wasserman, L. (2018).** Distribution-free predictive inference for regression. *J. Am. Stat. Assoc.*, 113(523), 1094–1111. DOI: `10.1080/01621459.2017.1307116`. — *Contribution:* Split-conformal regression & assumptions.
17. **Barber, R. F., Candès, E. J., Ramdas, A., & Tibshirani, R. J. (2023).** Conformal prediction beyond exchangeability. *Ann. Stat.*, 51(2), 816–845. DOI: `10.1214/23-AOS2276`. — *Contribution:* Coverage gap bounds under distribution shift / non-exchangeability.
18. **Gibbs, I., Cherian, J. J., & Candès, E. J. (2025).** Conformal prediction with conditional guarantees. *J. R. Stat. Soc. Ser. B*, 87(4), 1100–1126. DOI: `10.1093/jrsssb/qkaf008`. — *Contribution:* Exact formal limits of conditional coverage.
19. **Angelopoulos, A. N., & Bates, S. (2023).** Conformal prediction: a gentle introduction. *Found. Trends Mach. Learn.*, 16(4), 494–591. DOI: `10.1561/2200000101`. — *Contribution:* Practical calibration reference.

### Pillar D — Robust Estimation & Wind Sensor Fault Detection
20. **Huber, P. J. (1964).** Robust estimation of a location parameter. *Ann. Math. Stat.*, 35(1), 73–101. DOI: `10.1214/aoms/1177703732`. — *Contribution:* Huber loss underpinning IRLS modal fitting.
21. **Wind-turbine sensor anomaly context (optional supplementary citation):** *Wind Energy Science* (2025), "Fault detection in wind turbines using health index monitoring with variational autoencoders", DOI: `10.5194/wes-10-2841-2025` *(verify exact author list before Cycle 2 BibTeX entry)*.

*(Note: 20 fully verified entries + 1 optional pending author check. Zero unverified references will enter the BibTeX file.)*

---

## 5. Recommended Controlled Experiments Before Cycle 2 (Unconfounding Plan)

To make the JWEIA paper **genuinely defensible** without overclaiming, I recommend running **one fast, Python-only unconfounded ablation** (takes **< 5 min** locally using the existing `v0.4.0` CFD CSVs — zero OpenFOAM rerun needed!) **plus** clearly scoped decisions on the optional CFD items:

### 5.1 Essential (Fast, Local Python — Resolves E14, E10, E12)
1. **2×2×2 Factorial Ablation** (identical `cal`/`test` splits, identical `rooftop_perimeter` and `random` seeds, identical 1-draw *and* 10-draw calibration reported side by side, plus `ABSTAIN` rule held constant):
   - Factor A — Calibration scaling: `scalar` vs. `regional (pred_spd q25/q75)` vs. `regional_oracle (true_spd q25/q75 — diagnostic only, never deployed!)`
   - Factor B — Innovation threshold: `fixed 3.2` vs. `calibrated α=0.05` vs. `calibrated α=0.01` (sweep ROC curve: FAR vs. TPR across all 7 fault types!)
   - Factor C — System downgrade rule: `min_flagged = 1` vs. `2` (keeping `ABSTAIN` inflation trigger identical across both!)
   - *Payoff:* Proves causally (i) whether regional scaling alone improves wake coverage at constant RMSE, (ii) how much wake gap comes from `pred_spd` vs. `true_spd` misclassification, (iii) how `innov_thresh` drives the RMSE–FAR–TPR trade-off, and (iv) eliminates the `0.976` vs. `0.943` baseline mismatch.
2. **Calibration-split sensitivity check:** Run `regional_scales` with `n_cal_draws = 1` vs. `10`, and **direction-level block evaluation** (reporting per-direction coverage for all 7 held-out angles, not just pooled voxel means) to quantify exchangeability loss transparently.
3. **Diagnostic `stuck_last` check (optional ablation row):** Compare spatial-only gate vs. spatial + simple temporal zero-variance (`|u_t - u_{t-1}| < ε`) guard — cleanly demonstrates Hypothesis H3.

### 5.2 High-Value CFD Improvements (Optional for Cycle 1 vs. Future Work)
- **Recommended if time allows (~10–20 min total serial at `nice -n 19`):**
  1. Re-run `gci_coarse` *or* add a finer `wake_level=1` coarse mesh so all 3 GCI meshes share identical refinement topology (`wake_level=1`), and solve the exact non-uniform-ratio GCI equation [6].
  2. Extend oblique `dir_15–75°` iterations (or report convergence history plot plainly as a steady-RANS residual plateau for bluff-body corner separation).
- **Document transparently as limitations / future work unless user supplies data:**
  - **Raw AIJ Case A / Meng & Hibi (1998) CSVs** (if user downloads the official AIJ spreadsheet/CSV, we can immediately compute FAC2 / hit rate in Cycle 2!).
  - **Cross-geometry Abuja CBD (`exp/abuja-cbd-v0.5`)**: Recommend **NOT** mixing the single-direction, assumed-height, skewness-6.03 Abuja run into the main causal claims of this paper. Mention it concisely in Discussion / Future Work (or as a separate brief Section 5.x exploratory real-geometry stress test strictly labelled as *non-POD, assumed-height, unvalidated* — your decision!).

---

## 6. Planned Figure/Table Package, Template Audit & Zenodo Proposal

### 6.1 JWEIA Template Audit (`JWEIA_PHI_FLOW.zip`, Read-Only)
- Contents: `elsarticle.cls` (Elsevier Bundle 2025), `elsarticle-num.bst`, `elsarticle-template-num.tex`, `cas-refs.bib`.
- Template placeholder to fix in Cycle 2: `\journal{Nuclear Physics B}` → `\journal{Journal of Wind Engineering and Industrial Aerodynamics}`.
- JWEIA compliance checks: 3–5 `\begin{highlights}` bullets (`≤ 85 chars` each), separate graphical abstract (`≥ 531 × 1328 px`, 300 dpi, ~5:2 landscape), numbered bracketed citations `[1]` matching `elsarticle-num.bst`, DOIs on references, explicit Data & Code Availability statement, CRediT authorship statement, Declaration of Competing Interests.

### 6.2 Planned Figures & Tables (All Generated From Actual Data in Cycle 2)
- **Figure 1:** Isolated 1:1:2 building domain, ENU axes, wind-direction quadrant (`0°–90°`), and virtual sensor placement (`rooftop_perimeter` + representative `random`).
- **Figure 2:** Methodological architecture diagram (CFD reference → sparse observations & 7 faults → Huber-IRLS Gappy POD → innovation screening → region-conditional scaling → validity flags).
- **Figure 3:** Representative held-out flow slice (`dir=45°`): `CFD_RANS` reference speed | reconstructed speed | spatial error `|û - u|` (shared colour scales, masked solid, `u_x=0` contour).
- **Figure 4:** Regional uncertainty: predicted `σ` map alongside empirical coverage by flow region (`wake_q25`, `shear`, `freestream_q75`) and **reliability diagram** (50/80/90/95% nominal vs. empirical).
- **Figure 5:** Fault response: detection rate (TPR) vs. fault magnitude curves, **ROC / FAR–TPR threshold curve** from the unconfounded ablation, and fault-free system downgrade rate.
- **Tables:** (T1) CFD setup & verification summary (incl. residual plateau, `y+`, GCI caveats); (T2) Baseline reconstruction comparison (`IDW`, `RBF`, `GP`, `Gappy POD`, `FA-POD`) on LODO & MC-200; (T3) **Unconfounded 2×2×2 factorial ablation** (separating scaling, threshold, and downgrade rule); (T4) Full 7-fault detection table (`TPR`, `FAR`, `RMSE`, `PICP@95`).

### 6.3 Reproducibility & Zenodo Archival Proposal (**Option B — Not Created Yet**)
- **Recommendation:** **Option B — Dedicated, manuscript-specific Zenodo research artifact** (independent ZIP deposit, NOT auto-archiving the evolving `PHI-FLOW` repo).
  - *Includes:* frozen `v0.4.0` (or `v0.4.1-jweia` post-ablation) `src/phi_flow/` snapshot, `experiments/` scripts (incl. new factorial ablation), `cfd/cases/aij_multidir/`, derived CSV/JSON outputs supporting every table/figure, figure-generation scripts, `CITATION.cff`, `LICENSE` (MIT), `README_REPRODUCE.md` with exact commands and hashes.
  - *Excludes:* unrelated WIP branches (`exp/abuja-cbd-v0.5`), draft HTML teasers, bulky raw intermediate OpenFOAM restarts.
  - *Action status:* **Nothing deposited; no DOI minted.** Requires your explicit approval after Cycle 1 + ablation freeze.

---

## Decisions Needed From You to Close Cycle 1 Gate
1. **Approve running the fast (<5 min, Python-only) unconfounded 2×2×2 factorial ablation + ROC curve + `pred_spd` vs. `true_spd` diagnostic** (on a clean branch or separate script folder without overwriting `v0.4.0` tag)?
2. **Abuja CBD (`exp/abuja-cbd-v0.5`):** keep completely *out* of this JWEIA paper (Future Work paragraph only — **recommended**), or include as a brief exploratory stress-test subsection?
3. **Optional CFD upgrades:** stay with existing `v0.4.0` 7-dir + GCI (reporting limitations honestly), or also run a uniform `wake_level=1` coarse mesh for GCI / download AIJ Case A raw WT CSVs first?
4. **Confirm Option B (curated Zenodo artifact)** as the post-freeze archival strategy, and confirm author/email/ORCID details for Cycle 2 LaTeX frontmatter.
