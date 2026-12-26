# PHI-FLOW `v0.5.0-prep` — Preliminary Results Fact Sheet

> Strict format: numbers, setups, limits, and one-line evidence basis per claim. No proposal prose.
> Status labels: `CFD_RANS_UNCONVERGED` (OpenFOAM v2406 `simpleFoam`, residual > `1e-4` or missing probe-drift check / bounding > 0), `SYNTHETIC_ANALYTICAL_BASELINE` (analytical test fixture only).

## 1. Software, Gating Defaults & Test Suite
- Branch: `cleanup/v0.5-prep` (off immutable tag `v0.4.0` / `112faeb`), `pyproject.toml` version `0.5.0-prep`, MIT License. — *Evidence: git log and `LICENSE`.*
- Default `FaultAwareGappyPODReconstructor` parameters: `min_flagged_for_degraded=2`, `abstain_on_mult=False` (legacy `adaptive_mult >= 2.2` disabled due to 100% false `ABSTAIN` on fault-free CFD runs), `temporal_stuck_tol=None` (optional diagnostic zero-variance guard; threshold set from sensor resolution, not test data). — *Evidence: `src/phi_flow/reconstruction.py`.*
- Stale `v0.2.0` teaser PDF removed from `docs/`; `docs/academia_teaser.html` marked `SUPERSEDED`; `docs/polimi-phd-research-proposal.md` moved out of repo and added to `.gitignore`. — *Evidence: git diff on `cleanup/v0.5-prep`.*

## 2. CFD Setup, Exact Residual Audit & Grid Sensitivity
- Solver & model: OpenFOAM v2406 `simpleFoam`, `realizableKE`, `libatmosphericModels.so`, Richards–Hoxey ABL (`Uref=8.0 m/s` at `Zref=20 m`, `z0=0.05 m`, `Cs=1.0`, `Ks=0.49 m <= z_p`), square domain `[-100,100]^2 x [0,100] m`, `1:1:2` prism (`10x10x20 m`). — *Evidence: `cfd/cases/aij_multidir/run_quadrant.sh`.*
- `dir_0` final `Time = 550` (not `430` as previously noted in `v0.3.0`): `Ux=1.70e-5, Uy=4.04e-4, Uz=2.48e-4, p=1.54e-3, k=9.07e-5, eps=1.79e-5, cont=1.29e-9, tail_bnd=0` → `CFD_RANS_UNCONVERGED`. — *Evidence: `results/openfoam_multidir/quadrant/dir_0/log.simpleFoam.stage2`.*
- Oblique `dir_15–75°` final `Time = 450`: `p_init = 2.43e-2 – 3.01e-2`, `k_init = 1.62e-3 – 2.13e-3`, `eps_init = 4.31e-4 – 5.55e-4`, `tail_bnd=0` → `CFD_RANS_UNCONVERGED`. — *Evidence: `log.simpleFoam.stage2`.*
- `gci_coarse (wl=0, orig)` final `Time = 208`: `p_init=9.25e-5, k_init=2.03e-5, eps_init=1.64e-6, tail_bnd=0` (residual ≤ `1e-4`, **no probe-drift monitor saved**). — *Evidence: `results/openfoam_multidir/gci_coarse/dir_0/log.simpleFoam.stage2`.*
- `isolated_v02 (kOmegaSST)` final `Time = 306`: `tail_bnd=2` → `CFD_RANS_UNCONVERGED`. — *Evidence: `results/openfoam_isolated_building/log.simpleFoam`.*
- Wall `y+` (medium mesh, `52,744` cells): ground avg `46.7–47.0k`, building avg `25.9–29.0k` (high-`y+` wall-function regime, NOT wall-resolved). — *Evidence: `log.yPlus.real`.*
- Uniform `wake_level=1` Celik et al. (2008) GCI (`26,676 → 52,744 → 96,672` cells, `r21=1.224, r32=1.255`, NO assumed `p=2`):
  - `coarse_wl1 → medium` centerline RMS = `0.2404 m/s` (original `wl=0` was `0.9783 m/s`); `medium → fine` RMS = `0.0734 m/s`.
  - Wake length `L_w`: `24.699 → 27.674 → 27.595 m`, `e_a21 = 0.288%`, **oscillatory**, `p_obs` capped at `10.0`, **`asymptotic_range_ratio = 0.269 ≠ 1.0`**.
  - Peak reverse velocity `min U_x`: `-1.2788 → -1.3992 → -1.5396 m/s`, **monotonic** (`p=1.439`), `e_a21 = 9.119%`, **`GCI_fine = 33.789%`**.
  - **Grid independence is NOT claimed.** — *Evidence: `results/openfoam_multidir/gci_uniform_summary/gci_uniform_metrics.json`.*
- **Wind-tunnel validation status:** NOT validated (no raw AIJ Case A / Meng & Hibi 1998 or CEDVAL station CSVs ingested).

## 3. Diagonal Mirror Symmetry & Headline 4-Orbit Hold-Out
- Mirror check `(x,y)->(y,x), (u,v)->(v,u)`: `0↔90°` RMSE `0.0150 m/s` (`0.164% U_ref`), `15↔75°` `0.0265 m/s` (`0.288%`), `30↔60°` `0.0130 m/s` (`0.141%`). Only **4 independent orbits** exist: `{0,90}`, `{15,75}`, `{30,60}`, `{45}`. — *Evidence: `tests/test_phi_flow_core.py::test_quadrant_mirror_symmetry_derivation`.*
- Headline 4-orbit hold-out (`n_fit_orbits=2, n_cal_orbits=1, n_test_orbits=1`, `n_modes=2`):
  - `idw` RMSE `2.028 [1.863, 2.244]`, `wake_cov95=0.715`, `PICP@95=0.865`.
  - `rbf` RMSE `3.243 [2.092, 3.989]`, `wake_cov95=0.570`, `PICP@95=0.668`.
  - `gp` RMSE `2.061 [1.911, 2.252]`, `wake_cov95=0.905`, `PICP@95=0.973`, `NLL=1.275`.
  - `gappy_pod` RMSE `2.430 [1.310, 3.459]`, `wake_cov95=0.260`, `PICP@95=0.255`, `NLL=694.158`.
  - `fa_pod_scalar_fix32` RMSE `2.311`, `wake_cov95=0.908`, `MPIW=7.240`, `NLL=1.591`.
  - `fa_pod_reg_fix32` RMSE `2.311`, `wake_cov95=0.925`, `MPIW=6.107`, `NLL=1.477`.
  - `fa_pod_reg_cal` RMSE `2.307`, `wake_cov95=0.933`, `MPIW=5.646`, `NLL=1.518`. — *Evidence: `results/cfd_orbit_holdout/metrics.json`.*

## 4. Secondary 7-Direction LODO & Unconfounded `2⁴` Factorial Ablation
- **Regional scaling alone (`A`):** `0.0000 m/s` RMSE change; LODO wake cov `0.916→0.955` (`τ_z=3.2`, NLL `0.404→0.262`) and `0.840→0.899` (`τ_z=12.38`, NLL `0.622→0.512`, MPIW `1.816→1.826 m/s`).
- **Threshold alone (`B: 3.2→12.38`, χ₃ norm):** 100% of RMSE jump (`1.272→1.533 m/s`), FAR drop (`10.2%→1.3%`), wake cov drop (`-5.60 pp` under `A=1`), and TPR loss (`stuck_last_cal60 93%→0%`, `misplaced 65%→20%`).
- **Downgrade count alone (`C: min_flag 1→2`, `D=OFF`):** fault-free downgrades `76.0%→49.5%` (`τ_z=3.2`), `19.0%→1.0%` (`τ_z=12.38`).
- **Inflation `ABSTAIN` (`D`):** legacy `adaptive_mult >= 2.2` caused `100.0%` false `ABSTAIN` on healthy CFD runs (disabled by default).
- **Exploratory test-side sensitivity knee:** `τ_z ∈ [5, 6]` gives `FAR 4.5–5.8%`, `downgrade_min2 16–21%`, `RMSE 1.266–1.290 m/s`, `spike/drift/bias 96–100%`. **NOT used as a runtime default** (thresholds remain calibration-set derived).
- **Temporal zero-variance guard (`||u_t - u_{t-1}||_2 < 1e-6`):** catches `stuck_last_cal60` at `100%` TPR / `0%` FAR (requires consecutive-sample stream).
- **Conformal exchangeability:** calibration pools spatially correlated voxels across repeated noisy draws of 1 direction (`n_cal_dir = 1`). Coverage is **calibrated** and **marginal**, **NOT guaranteed under shift**, **NOT certified**.
