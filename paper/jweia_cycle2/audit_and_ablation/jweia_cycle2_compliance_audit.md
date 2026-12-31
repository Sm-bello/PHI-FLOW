# PHI-FLOW — Cycle 2: Claim-to-Evidence & JWEIA Compliance Audit

> **Status:** Complete package staged for **author review and approval**.  
> **Git state:** New local branch `cleanup/v0.5-prep` at commit `dbd2b9e` (branched off immutable `v0.4.0` / `112faeb`). **`main` untouched; not pushed, not tagged, not released; no Zenodo upload, no DOI minted, no journal submission.**  
> **Active WSL2 jobs:** Untouched (`reactingFoam` jobs never disturbed; new coarse mesh ran serial at `nice -n 19`).

---

## 1. Deliverable Inventory

| Deliverable | Path |
|---|---|
| **JWEIA LaTeX Manuscript** | [main.tex](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_cycle2/manuscript/main.tex) |
| **Verified BibTeX (20 DOIs, 0 uncited)** | [references.bib](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_cycle2/manuscript/references.bib) |
| **Elsevier Class & Style** | `elsarticle.cls`, `elsarticle-num.bst` (extracted from `JWEIA_PHI_FLOW.zip`) |
| **Figures (PDF + 300-dpi PNG)** | [figures/](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_cycle2/manuscript/figures/) (`fig1`–`fig6` + `graphical_abstract.png`, 2000×800 px 5:2) |
| **Option B Zenodo Staging Folder** | [zenodo_staging/](file:///C:/Users/User/.gemini/antigravity/brain/f50cea42-de82-41d4-b4d2-890bcd7b6ed6/jweia_cycle2/zenodo_staging/) (`.zenodo.json`, `CITATION.cff`, `LICENSE`, `README_ARTIFACT.md`, `code/`, `derived_results/`, `dataset/`) |
| **Clean Repo Branch** | `cleanup/v0.5-prep` (`dbd2b9e`, `18 files changed, +1732 / -538`) |
| **Excluded Draft Proposal (saved safely)** | `C:\Users\User\Desktop\COMPLETED_PROJECTS\_excluded_drafts\polimi-phd-research-proposal.md` |

---

## 2. Independent Claim-to-Evidence Audit

| Manuscript Claim | Exact Source Artifact | Verified? |
|---|---|---|
| Diagonal mirror symmetry (`0↔90°`: `0.0150 m/s`, `15↔75°`: `0.0265 m/s`, `30↔60°`: `0.0130 m/s`) | `tests/test_phi_flow_core.py::test_quadrant_mirror_symmetry_derivation` & `cfd_residual_and_symmetry_audit.json` | **PASS** |
| Headline 4-orbit hold-out (`idw 2.028`, `gp 2.061`, `gappy_pod 2.430`, `fa_pod_reg_cal 2.307`, wake cov `0.908→0.925→0.933`, MPIW `7.240→6.107→5.646`) | `results/cfd_orbit_holdout/metrics.json` | **PASS** |
| Orthogonal $2^4=16$ factorial ablation (Factor A: `0.000` RMSE, `+3.91/+5.86 pp` wake cov, NLL `−0.14/−0.11`; Factor B: 100% of RMSE/FAR/TPR; Factor C: downgrade `76→49.5%`, `19→1.0%`; Factor D: `100%` false `ABSTAIN`) | `jweia_ablation/factorial_2x2x2x2.csv` | **PASS** |
| `pred_spd` confusion matrix (`89.3%` wake / `84.2%` shear / `66.8%` free recall) & oracle gap (`0.899→0.923`, `0°` `0.789→0.819`, `90°` `0.845→0.905`) | `jweia_ablation/ablation_raw_results.json` | **PASS** |
| Test-side $\tau_z$ sweep (`[5,6]` exploratory knee; `12.38` → `stuck_last_cal60 = 0%`; `18.0` → `2–4%`) | `jweia_ablation/threshold_sweep.csv` | **PASS** |
| Temporal zero-variance guard (`||Δu||<1e-6` → `100%` TPR / `0%` FAR, consecutive stream required) | `jweia_ablation/ablation_raw_results.json` + `tests/test_phi_flow_core.py` | **PASS** |
| `n_cal_draws=1` vs `10` (`0.9395` vs `0.9410` wake cov; `1.78%` vs `1.25%` FAR) | `jweia_ablation/ablation_raw_results.json` | **PASS** |
| Uniform `wake_level=1` Celik (2008) GCI (`coarse_wl1→med` RMS `0.2404`, `med→fine` `0.0734`, `L_w` oscillatory ratio `0.269`, `min U_x GCI_fine = 33.789%`) | `results/openfoam_multidir/gci_uniform_summary/gci_uniform_metrics.json` | **PASS** |
| Slice height in `fig3_reconstruction_slice` (`z = 9.0 m`) | Fixed in `main.tex` to match exact nearest grid plane `z = 9.0 m` | **PASS** |
| Stale claims (`Day-1`, `8.5`, `97.7`, `-1.05`) in `main.tex` | Automated grep = `0` hits; all 4 `guarantees` hits properly negated | **PASS** |
| Test suite on `cleanup/v0.5-prep` | `pytest -W ignore -v` → **`14 passed in 19.24s`**, **`PYTEST_EXIT_CODE=0`** | **PASS** |

---

## 3. JWEIA Journal-Compliance Checklist

- [x] `\journal{Journal of Wind Engineering and Industrial Aerodynamics}` (template placeholder `Nuclear Physics B` replaced).
- [x] Sole author: **Mohammed Bello Sani**, Physics Hybrid Integrity Lab (PHI Lab), Nigeria.
- [x] Zero invented email/ORCID/funding/DOI — explicit `TODO_CORRESPONDING_EMAIL`, `TODO_ORCID`, `TODO_ZENODO_VERSION_DOI`, `TODO_ACKNOWLEDGEMENTS_AND_FUNDING`.
- [x] `5` `\begin{highlights}` bullets, all **`≤ 84` raw chars (`≤ 78` plain chars)** (limit: `85 chars`).
- [x] Separate `graphical_abstract.png` (`2000 × 800 px`, `5:2` landscape, `300 dpi`).
- [x] `20` DOI-verified references in `references.bib`, **`0` missing**, **`0` uncited** (using supplied `elsarticle-num.bst`).
- [x] All `20` labels and `11` cross-references verified.
- [x] CRediT, Competing Interest, Data & Code Availability, and Acknowledgements sections present.
- [ ] **Author action before compiling/submitting:** run `pdflatex` + `bibtex` (no LaTeX compiler detected locally; upload `jweia_cycle2/manuscript/` straight to Overleaf!), fill in the 4 `TODO_*` placeholders, and verify whether JWEIA requires double-spaced `review` class option on submission.
- [ ] **Note on `fig3`:** `dir_45` slice shows `FA-POD` trained on `{0°, 15°}`, calibrated on `30°` — clear visual illustration of extreme 2-orbit extrapolation error & matching `σ_vec`.

---

## 4. Final Residual Table — All Unconverged Cases (`CFD_RANS_UNCONVERGED`)

Strict dual criterion: **all initial residuals `≤ 1e-4` AND `0` trailing bounding messages AND saved probe-drift history**.

| Case | `T_end` | `Ux_init` | `Uy_init` | `Uz_init` | `p_init` | `k_init` | `eps/omega` | `cont_glob` | Tail `bnd` | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `quadrant/dir_0` | 550 | `1.70e-05` | `4.04e-04` | `2.48e-04` | **`1.54e-03`** | `9.07e-05` | `1.79e-05` | `1.29e-09` | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_15` | 450 | `4.69e-04` | `1.46e-03` | `7.67e-03` | **`2.98e-02`** | `1.97e-03` | `4.31e-04` | `5.29e-09` | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_30` | 450 | `5.78e-04` | `8.49e-04` | `7.99e-03` | **`3.00e-02`** | `2.13e-03` | `5.55e-04` | `1.60e-08` | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_45` | 450 | `5.31e-04` | `5.17e-04` | `6.12e-03` | **`2.43e-02`** | `1.62e-03` | `4.57e-04` | `-8.11e-08` | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_60` | 450 | `8.42e-04` | `5.73e-04` | `7.93e-03` | **`2.98e-02`** | `2.11e-03` | `5.50e-04` | `5.07e-08` | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_75` | 450 | `1.43e-03` | `4.61e-04` | `7.48e-03` | **`3.01e-02`** | `1.97e-03` | `4.32e-04` | `3.73e-08` | 0 | `CFD_RANS_UNCONVERGED` |
| `quadrant/dir_90` | 450 | `2.94e-04` | `1.26e-05` | `1.79e-04` | **`1.35e-03`** | `6.08e-05` | `1.19e-05` | `8.24e-10` | 0 | `CFD_RANS_UNCONVERGED` |
| `gci_coarse (wl=0, orig)` | 208 | `2.94e-06` | `8.21e-05` | `4.48e-05` | `9.25e-05` | `2.03e-05` | `1.64e-06` | `1.83e-09` | 0 | `CFD_RANS_UNCONVERGED`* |
| `gci_coarse_wl1 (new)` | 550 | `1.45e-05` | `3.01e-04` | `1.59e-04` | **`1.31e-03`** | `4.86e-05` | `9.02e-06` | `-1.28e-09` | 0 | `CFD_RANS_UNCONVERGED` |
| `gci_medium (wl=1)` | 550 | `1.70e-05` | `4.04e-04` | `2.48e-04` | **`1.54e-03`** | `9.07e-05` | `1.79e-05` | `1.29e-09` | 0 | `CFD_RANS_UNCONVERGED` |
| `gci_fine (wl=1)` | 550 | `2.96e-05` | `8.12e-04` | `4.77e-04` | **`2.27e-03`** | `1.60e-04` | `3.87e-05` | `1.52e-09` | 0 | `CFD_RANS_UNCONVERGED` |
| `isolated_v02 (kOmegaSST)` | 306 | `7.50e-07` | `1.45e-05` | `5.61e-05` | `3.87e-05` | `9.15e-05` | `1.08e-06` | `3.21e-10` | **2** | `CFD_RANS_UNCONVERGED` |

*\*Residual `≤ 1e-4` achieved, but lacks a saved probe-drift monitor.*

---

## 5. Exact Files Changed on `cleanup/v0.5-prep` (`dbd2b9e`) & Merge Commands
**18 files changed (`+1732 / -538`):**
- Modified: `.gitignore`, `CITATION.cff`, `README.md`, `docs/academia_teaser.html` (`SUPERSEDED` banner), `docs/preliminary-results-facts.md`, `experiments/analyze_gci.py` (exact Celik 2008), `pyproject.toml` (`0.5.0-prep`), `results/openfoam_multidir/gci_summary/gci_metrics.json`, `src/phi_flow/reconstruction.py` (`abstain_on_mult=False`, `min_flagged_for_degraded=2`, optional `temporal_stuck_tol`), `tests/test_phi_flow_core.py` (`14/14 passed`, exit code `0`).
- Added: `.zenodo.json`, `experiments/run_orbit_holdout.py`, `results/cfd_orbit_holdout/{metrics.json,report.md}`, `results/openfoam_multidir/gci_uniform_summary/{gci_uniform_metrics.json,fig_gci_uniform.png}`.
- Deleted from repo: `docs/PHI-FLOW_Academia_Research_Note_v0.2.pdf`, `docs/polimi-phd-research-proposal.md` (moved safely to `COMPLETED_PROJECTS\_excluded_drafts\`).

**Commands for you to review & merge later (NOT executed by me):**
```powershell
git checkout cleanup/v0.5-prep
git diff v0.4.0..cleanup/v0.5-prep --stat
git push -u origin cleanup/v0.5-prep
# After PR review / approval only:
git checkout main
git merge --no-ff cleanup/v0.5-prep
git push origin main
```
*(Do NOT upload `zenodo_staging/` or mint a DOI until you fill in `TODO_CORRESPONDING_EMAIL` / `TODO_ORCID` and explicitly approve the frozen release.)*
