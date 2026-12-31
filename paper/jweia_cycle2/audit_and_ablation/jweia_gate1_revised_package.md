# PHI-FLOW — JWEIA Revised Gate 1 Package (Post-Ablation Review)

> **Evidence baseline:** `PHI-FLOW v0.4.0` (immutable tag `v0.4.0`, commit `112faeb`, **untouched**).  
> **New experiments location:** Isolated artifact folder `jweia_ablation/` (read-only against `v0.4.0`; zero repository mutations; zero active `reactingFoam` impact).  
> **Scope lock:** **Abuja CBD (`exp/abuja-cbd-v0.5`) excluded from main manuscript** (Future Work only). **No LaTeX assembly, no GitHub release, no Zenodo deposit/DOI yet.**  
> **Data-source label:** `CFD_RANS` (OpenFOAM v2406 `simpleFoam`, `realizableKE`).

---

## 1. Exact Experimental Configurations & Raw Outputs

### 1.1 Orthogonal $2^4 = 16$ Factorial Design
All 16 cells hold **`n_cal_draws = 10`** constant (removing the hidden 1-vs-10 draw nuisance present in `v0.4.0`'s original `run_v04_comparison.py`) and use identical 3-way splits (`fit ≠ cal ≠ test`, `assert_no_snapshot_leakage`) and identical random seeds (`N=16`, `σ=0.25 m/s`, `n_modes=4`, `ridge=0.15`; 7 LODO directions + 200-seed MC on held-out `dir=45°`, `cal=60°`):

| Factor | Level `0` | Level `1` |
|---|---|---|
| **A — Calibration scaling** | `scalar` (single `s_cal`) | `regional` (`s_wake`, `s_shear`, `s_free` via `pred_spd q25/q75`) |
| **B — Spatial innovation threshold** ($\tau_z$, $\chi_3$ norm) | `fixed(3.20)` | `cal(α=0.01)` (`1.10 × q_0.99`, clipped `[3.2, 14.0]`; `12.38` on `cal=60°`) |
| **C — `DEGRADED` flagged-sensor trigger** | `min_flag = 1` | `min_flag = 2` |
| **D — Inflation `ABSTAIN` trigger (`adaptive_mult ≥ 2.2`)** | `ON` | `OFF` |

**Exact innovation norm verified in `v0.4.0` (`src/phi_flow/reconstruction.py`):**
$$z_i = \sqrt{\sum_{c \in \{u,v,w\}} \left(\frac{r_{i,c}}{\sigma_{\text{exp},i,c}}\right)^2}$$
Because $z_i$ follows a $\chi_3$ norm under zero bias, `innov_ratio = median(clean_z) / 1.538` uses the $\chi_3$ theoretical median ($\sqrt{\chi^2_{3,0.5}} \approx 1.538$). The calibrated threshold `12.38` is $3.67\times$ the ideal $\chi_3$ 99th percentile (`3.368`), quantifying out-of-angle POD model-form mismatch.

### 1.2 Full $2^4 = 16$ Raw Results Table (`factorial_2x2x2x2.csv`)

| Config | A (scale) | B ($\tau_z$) | C (`min`) | D (`abs≥2.2`) | LODO RMSE | LODO Wake RMSE | LODO PICP@95 | LODO Wake Cov | LODO Shear Cov | LODO Free Cov | LODO MPIW | LODO NLL | MC RMSE | MC Wake Cov | MC FAR | MC Degr. | MC Abst. |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `A0B0C0D0` | scalar | 3.20 | 1 | ON | 1.2720 | 2.1297 | 0.9729 | 0.9159 | 0.9881 | 0.9995 | 2.5870 | 0.4039 | 0.9545 | 0.9334 | 0.1016 | 1.000 | 1.000 |
| `A0B0C0D1` | scalar | 3.20 | 1 | OFF | 1.2720 | 2.1297 | 0.9729 | 0.9159 | 0.9881 | 0.9995 | 2.5870 | 0.4039 | 0.9545 | 0.9334 | 0.1016 | 0.760 | 0.000 |
| `A0B0C1D0` | scalar | 3.20 | 2 | ON | 1.2720 | 2.1297 | 0.9729 | 0.9159 | 0.9881 | 0.9995 | 2.5870 | 0.4039 | 0.9545 | 0.9334 | 0.1016 | 1.000 | 1.000 |
| `A0B0C1D1` | scalar | 3.20 | 2 | OFF | 1.2720 | 2.1297 | 0.9729 | 0.9159 | 0.9881 | 0.9995 | 2.5870 | 0.4039 | 0.9545 | 0.9334 | 0.1016 | 0.495 | 0.000 |
| `A0B1C0D0` | scalar | 12.38 | 1 | ON | 1.5334 | 2.5310 | 0.9412 | 0.8404 | 0.9641 | 0.9960 | 1.8157 | 0.6216 | 1.0174 | 0.8900 | 0.0125 | 1.000 | 1.000 |
| `A0B1C0D1` | scalar | 12.38 | 1 | OFF | 1.5334 | 2.5310 | 0.9412 | 0.8404 | 0.9641 | 0.9960 | 1.8157 | 0.6216 | 1.0174 | 0.8900 | 0.0125 | 0.190 | 0.000 |
| `A0B1C1D0` | scalar | 12.38 | 2 | ON | 1.5334 | 2.5310 | 0.9412 | 0.8404 | 0.9641 | 0.9960 | 1.8157 | 0.6216 | 1.0174 | 0.8900 | 0.0125 | 1.000 | 1.000 |
| `A0B1C1D1` | scalar | 12.38 | 2 | OFF | 1.5334 | 2.5310 | 0.9412 | 0.8404 | 0.9641 | 0.9960 | 1.8157 | 0.6216 | 1.0174 | 0.8900 | 0.0125 | 0.010 | 0.000 |
| `A1B0C0D0` | regional | 3.20 | 1 | ON | 1.2720 | 2.1297 | 0.9764 | **0.9550** | 0.9801 | 0.9903 | 2.7094 | **0.2618** | 0.9545 | **0.9632** | 0.1016 | 1.000 | 1.000 |
| `A1B0C0D1` | regional | 3.20 | 1 | OFF | 1.2720 | 2.1297 | 0.9764 | **0.9550** | 0.9801 | 0.9903 | 2.7094 | **0.2618** | 0.9545 | **0.9632** | 0.1016 | 0.760 | 0.000 |
| `A1B0C1D0` | regional | 3.20 | 2 | ON | 1.2720 | 2.1297 | 0.9764 | **0.9550** | 0.9801 | 0.9903 | 2.7094 | **0.2618** | 0.9545 | **0.9632** | 0.1016 | 1.000 | 1.000 |
| `A1B0C1D1` | regional | 3.20 | 2 | OFF | 1.2720 | 2.1297 | 0.9764 | **0.9550** | 0.9801 | 0.9903 | 2.7094 | **0.2618** | 0.9545 | **0.9632** | 0.1016 | 0.495 | 0.000 |
| `A1B1C0D0` | regional | 12.38 | 1 | ON | 1.5334 | 2.5310 | 0.9418 | 0.8990 | 0.9493 | 0.9697 | 1.8257 | 0.5120 | 1.0174 | 0.9410 | 0.0125 | 1.000 | 1.000 |
| `A1B1C0D1` | regional | 12.38 | 1 | OFF | 1.5334 | 2.5310 | 0.9418 | 0.8990 | 0.9493 | 0.9697 | 1.8257 | 0.5120 | 1.0174 | 0.9410 | 0.0125 | 0.190 | 0.000 |
| `A1B1C1D0` | regional | 12.38 | 2 | ON | 1.5334 | 2.5310 | 0.9418 | 0.8990 | 0.9493 | 0.9697 | 1.8257 | 0.5120 | 1.0174 | 0.9410 | 0.0125 | 1.000 | 1.000 |
| `A1B1C1D1` | regional | 12.38 | 2 | OFF | 1.5334 | 2.5310 | 0.9418 | 0.8990 | 0.9493 | 0.9697 | 1.8257 | 0.5120 | 1.0174 | 0.9410 | 0.0125 | 0.010 | 0.000 |

### 1.3 Isolated Causal Main Effects (Zero Confounding)
- **Factor A (`scalar → regional`, identical B, C, D):**
  - RMSE / Wake RMSE / Sensor FAR / Downgrade: **exactly zero change (`0.0000`).**
  - LODO Wake q25 coverage: **`+3.91 pp`** at `B=0` (`0.9159 → 0.9550`) and **`+5.86 pp`** at `B=1` (`0.8404 → 0.8990`, at virtually identical MPIW: `1.8157 → 1.8257 m/s`, `+0.010 m/s`!).
  - LODO Gaussian NLL: **`−0.1421`** at `B=0` (`0.4039 → 0.2618`) and **`−0.1096`** at `B=1` (`0.6216 → 0.5120`).
  - MC-200 Wake q25 coverage: **`+2.98 pp`** at `B=0` (`0.9334 → 0.9632`) and **`+5.10 pp`** at `B=1` (`0.8900 → 0.9410`).
- **Factor B (`fixed 3.20 → cal 12.38`, identical A, C, D):**
  - **100% responsible for the RMSE degradation:** LODO `1.2720 → 1.5334 m/s` (`+0.2614 m/s`), MC `0.9545 → 1.0174 m/s`.
  - **100% responsible for the sensor FAR drop:** `10.16% → 1.25%` (`8×` lower).
  - **100% responsible for the TPR collapse:** `stuck_last_cal60` `93% → 0.0%`, `misplaced` `65% → 20%`, `stuck_zero` `100% → 89%`, `drift` `100% → 90%`, `bias` `99% → 92%`, `spike` `100% → 97%`.
  - **Reduces wake coverage** (`−5.60 pp` under `A=1`, `−7.55 pp` under `A=0`) and narrows MPIW (`2.71 → 1.83 m/s`) because looser gating keeps discrepant sensors during refitting, inflating actual error faster than `innov_ratio` inflates `σ`!
- **Factor C (`min_flag 1 → 2`, when `D=OFF`):**
  - Reduces fault-free system downgrade rate **`76.0% → 49.5%`** (`B=0`) and **`19.0% → 1.0%`** (`B=1`). Zero effect on RMSE, coverage, or sensor FAR.
- **Factor D (`adaptive_mult ≥ 2.2` `ABSTAIN` trigger ON vs. OFF):**
  - **Critical finding:** When `D=ON`, **100.0% of fault-free MC runs trigger `ABSTAIN`**, because calibrated conformal multipliers (`~4.3` scalar, `~5.0` mean regional) always exceed `2.2` under out-of-angle CFD mismatch. The legacy scalar-only `ABSTAIN` rule was comparing a *calibrated* total multiplier against a threshold calibrated for *unscaled* `innov_ratio`.

### 1.4 Side-Studies Summary
1. **`n_cal_draws = 1` vs. `10` (`cal=60°`, identical layout):**
   - `1 draw`: `s_wake=9.835, raw_scalar=4.085, innov_thresh=10.569`, MC regional wake cov = **`0.9395`**, FAR = `1.78%`.
   - `10 draws`: `s_wake=10.475, raw_scalar=4.336, innov_thresh=12.375`, MC regional wake cov = **`0.9410`**, FAR = `1.25%`.
   - *Conclusion:* Regional wake-coverage gain is **not** an artifact of 10× repeated draws (`Δ = 0.0015`), though voxel/draw dependence still prohibits claiming finite-sample conformal guarantees.
2. **`pred_spd` vs. `true_spd` regional confusion matrix (7 LODO dirs):**
   - Row-normalized (`true → pred`): `wake_q25` = **`[89.3%, 7.7%, 3.0%]`**, `mid_shear` = **`[8.1%, 84.2%, 7.7%]`**, `freestream_q75` = **`[0.0%, 33.2%, 66.8%]`**.
   - **Oracle diagnostic wake coverage vs. deployable `pred_spd`:**
     - `0°` (extrapolation boundary): `0.789` (pred) → `0.819` (oracle) vs. `0.747` (scalar).
     - `15°–75°` (interior angles): `0.914–0.971` (pred) vs. `0.923–0.982` (oracle).
     - `90°` (extrapolation boundary): `0.845` (pred) → `0.905` (oracle) vs. `0.795` (scalar).
     - *7-dir mean:* `0.840` (scalar `A0B1`) → `0.899` (regional `pred` `A1B1`) → `0.923` (regional `oracle` diag). Thus **`~2.4 pp`** of the remaining wake deficit (`0.899` vs. `0.950`) comes from `pred_spd` misclassification and **`~2.7 pp`** comes from out-of-angle extrapolation shift (concentrated at boundary angles `0°` and `90°`).
3. **Threshold sensitivity sweep (`threshold_sweep.csv`, 11 values $\tau_z \in [2.0, 18.0]$):**
   - Reveals a **much cleaner operating knee at $\tau_z \in [5.0, 6.0]$**: `sensor FAR = 4.5–5.8%`, `downgrade_min2 = 16–21%`, `LODO RMSE = 1.266–1.290 m/s` (no `+0.26 m/s` penalty!), `stuck_zero = 98%`, `spike/drift/bias = 96–100%`, `stuck_last_cal60 = 80–85%`, `misplaced = 45–53%`.
   - At $\tau_z = 18.0$, `spike`, `drift`, `bias`, and `stuck_last_pert4` all collapse to **`2–4%` TPR**.
4. **Temporal zero-variance guard on `stuck_last_cal60`:**
   - Spatial-only gate ($\tau_z = 12.38$): **`0.0%` TPR**.
   - Simple consecutive-sample check (`||u_t - u_{t-1}||_2 < 1e-6 m/s`): **`100.0%` TPR, `0.0%` healthy FAR** *(requires temporal sensor stream; not applicable to single-snapshot static inference)*.

---

## 2. Uniform `wake_level=1` Grid Refinement & Exact Celik (2008) GCI

Ran one **new isolated coarse mesh (`gci_coarse_wl1`, `26,676` cells, `wake_level=1`, `Mesh OK`, `trailing_bounding=0`, `Time=550`)** in `~/phi_flow_runs/aij_gci_uniform/` without modifying or overwriting the original `v0.4.0` GCI files!

| Mesh | Cells | `wake_level` | `min U_x` (m/s) | `L_w` (m) | `L_w / H` | RMS to medium (m/s) |
|---|---:|---:|---:|---:|---:|---:|
| `coarse_wl0_orig` (`v0.4.0`) | 13,152 | 0 | −1.4617 | 17.350 | 0.868 | 0.9783 |
| **`coarse_wl1_new` (uniform)** | **26,676** | **1** | **−1.2788** | **24.699** | **1.235** | **0.2404** |
| `medium_wl1` (`v0.4.0`) | 52,744 | 1 | −1.3992 | 27.674 | 1.384 | — |
| `fine_wl1` (`v0.4.0`) | 96,672 | 1 | −1.5396 | 27.595 | 1.380 | 0.0734 |

**Exact Celik et al. (2008) fixed-point GCI (`coarse_wl1_new → medium_wl1 → fine_wl1`, uniform ratios `r21=1.224, r32=1.255`):**
- **Wake reattachment length `L_w`:** `e_a21 = 0.288%`, `e_a32 = 10.749%`, **oscillatory convergence** (`ε21=+0.079 m`, `ε32=−2.975 m`), `p_obs` hit `10.0` cap, **`asymptotic_range_ratio = 0.269 ≠ 1.0`** → do **NOT** present `GCI_fine = 0.055%` (nor legacy `0.72%`) as proof of asymptotic grid independence; report `e_a21 = 0.29%` and `med→fine` centerline RMS `0.0734 m/s` directly!
- **Peak reverse velocity `min U_x`:** **monotonic convergence** (`p = 1.439`), `e_a21 = 9.119%`, `e_a32 = 8.605%`, **`GCI_fine = 33.79%`**, `asymptotic_range_ratio = 1.625` → local peak reverse velocity is **NOT** grid-independent on `96,672` cells!

---

## 3. Updated Evidence Ledger (`v0.4.0` + Gate 1 Post-Ablation)

| ID | Old Status | New Status | Evidence Summary |
|---|---|---|---|
| E14 | UNRESOLVED (4-way confound) | **RESOLVED (VERIFIED)** | Complete $2^4=16$ orthogonal ablation (`factorial_2x2x2x2.csv`) cleanly separates Factors A, B, C, D. |
| E11 | INTERPRETATION (threshold causes RMSE/FAR/TPR) | **VERIFIED** | Factor B alone accounts for `100%` of RMSE (`+0.261 m/s`), FAR (`10.2%→1.3%`), and TPR changes. |
| E12 | INTERPRETATION (regional scaling lifts wake cov) | **VERIFIED** | Factor A alone lifts LODO wake cov `+3.91 pp` (`B=0`) / `+5.86 pp` (`B=1`) and reduces NLL by `0.11–0.14` with `0.000 m/s` RMSE change. |
| E10 | REPORTED (`0.976` vs `0.943` & iter typo) | **VERIFIED & RECONCILED** | `n_cal_draws` check + Factor D bug explain cross-run differences; `dir_0` ends at `Time=550` (not `430`). |
| E8 | VERIFIED (legacy non-uniform GCI) | **UPGRADED (VERIFIED, CAVEAT STRENGTHENED)** | Uniform `wake_level=1` GCI confirms `L_w` oscillatory (`e_a21=0.29%`) and **`min U_x` GCI = `33.79%`** (NOT grid-independent!). |
| E17 | *(NEW)* | **VERIFIED** | `pred_spd` vs `true_spd` confusion matrix (`89.3%` wake recall, `66.8%` free recall) + oracle gap (`~2.4 pp`) + boundary-angle (`0°/90°`) drop. |
| E18 | *(NEW)* | **VERIFIED** | Factor D `adaptive_mult ≥ 2.2` triggers **`100%` false `ABSTAIN`** on healthy CFD runs (conflates conformal scale with `innov_ratio`). |
| E19 | *(NEW)* | **VERIFIED** | Temporal zero-variance check catches `stuck_last_cal60` at **`100%` TPR / `0%` FAR** (vs. `0%` spatial-only). |
| E13 | UNRESOLVED (no WT validation) | **UNRESOLVED (retained honestly)** | Raw AIJ Case A / Meng & Hibi (1998) station CSVs not yet ingested. |
| E15 | UNRESOLVED (single prism, steady RANS, oblique `p_init`) | **UNRESOLVED (retained honestly)** | Oblique `15°–75°` `p_init = 0.024–0.030`; high `y+` (`26k–47k`); no LES/DES/rotor/cross-geometry. |
| E16 | UNRESOLVED (conformal exchangeability) | **UNRESOLVED (bounded explicitly)** | Voxel dependence & `n_cal_dir = 1` prevent formal finite-sample conformal guarantees; report per-direction distributions. |

---

## 4. Revised Scientific Storyline & Contribution Statement

**Revised central question (interaction-centered):**
> *How do region-conditional uncertainty calibration, spatial innovation-screening thresholds, and system-level downgrade rules interact to govern the accuracy, regional reliability, false-alarm rate, and fault-detection sensitivity of sparse urban wind-field reconstruction across unseen wind directions?*

**Revised contribution statements (strictly evidence-backed):**
1. **Orthogonal $2^4$ reliability decomposition:** We decouple uncertainty calibration, innovation-gating threshold, flagged-sensor downgrade count, and inflation-based abstention inside a Huber-IRLS Gappy POD framework for isolated-building RANS wind fields — showing that *regional uncertainty calibration* and *innovation screening* act on **different, partially opposing** reliability axes (regional scaling reallocates width to wakes and improves NLL at zero RMSE cost, whereas loosening the spatial threshold lowers FAR at the expense of RMSE, wake coverage, and fault TPR).
2. **Quantification of calibration–extrapolation and screening–identifiability limits:** Using a predicted-speed vs. true-speed region diagnostic, per-direction boundary analysis (`0°`/`90°`), and an 11-point $\tau_z$ sensitivity curve, we separate wake under-coverage due to region misclassification (`~2.4 pp`) from out-of-angle extrapolation shift (`~2.7 pp`), identify a balanced operating knee ($\tau_z \in [5, 6]$), and prove mechanically why purely spatial screening misses stale adjacent-angle readings (resolved only by temporal persistence checks).
3. **Transparent CFD verification and reproducibility protocol:** We report both uniform-refinement `wake_level=1` Celik (2008) GCI results — explicitly disclosing oscillatory wake-length convergence and non-converged local peak reverse flow (`GCI_fine = 33.8%` on `min U_x`) — and a reproducible MIT-licensed software/artifact separation distinguishing verified solver behaviour from unvalidated field accuracy.

---

## 5. Raw Output Files Generated (All Read-Only Outside Repo)
- [run_jweia_factorial_ablation.py](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_ablation/run_jweia_factorial_ablation.py)
- [factorial_2x2x2x2.csv](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_ablation/factorial_2x2x2x2.csv)
- [threshold_sweep.csv](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_ablation/threshold_sweep.csv)
- [per_direction_diagnostics.csv](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_ablation/per_direction_diagnostics.csv)
- [ablation_raw_results.json](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_ablation/ablation_raw_results.json)
- [fig_threshold_sensitivity.png](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_ablation/fig_threshold_sensitivity.png)
- [fig_region_diagnostic.png](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_ablation/fig_region_diagnostic.png) *(minor legend overlap at 75° to polish in Cycle 2)*
- [gci_uniform_metrics.json](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_ablation/gci_uniform/gci_uniform_metrics.json)
- [fig_gci_uniform.png](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_ablation/gci_uniform/fig_gci_uniform.png)

---

## Gate 1 Re-Review Decision Needed
Ready for **Cycle 2 (Publication Readiness: polished 300 dpi figures + Graphical Abstract + BibTeX + JWEIA LaTeX assembly + Option B Zenodo staging folder — still no deposit/DOI/submission)** upon your approval. Please confirm:
1. Approve **Gate 1 closure** with the revised findings and honest limitations above (including reporting `min U_x` GCI `33.8%` and Factor D's `100%` false-abstention bug transparently).
2. Confirm **author metadata** for LaTeX frontmatter (correspondence email, ORCID if any, and whether to list any co-authors or single-author).
3. Confirm whether you want **Option B's curated staging folder** assembled alongside the LaTeX project (without publishing/minting a DOI).
