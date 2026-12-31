# PHI-FLOW `v0.5-prep` — Headline 4-Orbit Symmetry-Aware Hold-Out (`CFD_RANS_UNCONVERGED`)

> Diagonal mirror symmetry (`θ ↔ 90°−θ`) reduces the 7 CFD directions to **4 independent flow orbits**: `{0°,90°}`, `{15°,75°}`, `{30°,60°}`, `{45°}`.
> Both twins of the held-out orbit are excluded from `fit` and `cal` (only 2 independent orbits remain in `fit`; `n_modes=2`).
> Coverage is **empirical and marginal/region-stratified** — NOT guaranteed under distribution shift, NOT certified.

| Method | RMSE (m/s) [min, max] | Wake RMSE | PICP@95 | Wake q25 Cov | Shear Cov | Free Cov | MPIW@95 | NLL | ABSTAIN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `idw` | 2.028 [1.863, 2.244] | 2.916 | 0.865 | **0.715** | 0.924 | 0.898 | 3.102 | 1.780 | 0/7 |
| `rbf` | 3.243 [2.092, 3.989] | 3.886 | 0.668 | **0.570** | 0.688 | 0.724 | 2.259 | 3.514 | 0/7 |
| `gp` | 2.061 [1.911, 2.252] | 3.075 | 0.973 | **0.905** | 0.994 | 0.999 | 5.030 | 1.275 | 0/7 |
| `gappy_pod` | 2.430 [1.310, 3.459] | 2.689 | 0.255 | **0.260** | 0.258 | 0.244 | 0.173 | 694.158 | 0/7 |
| `fa_pod_scalar_fix32` | 2.311 [1.250, 3.459] | 2.968 | 0.959 | **0.908** | 0.979 | 0.971 | 7.240 | 1.591 | 6/7 |
| `fa_pod_reg_fix32` | 2.311 [1.250, 3.459] | 2.968 | 0.959 | **0.925** | 0.967 | 0.975 | 6.107 | 1.477 | 6/7 |
| `fa_pod_reg_cal` | 2.307 [1.262, 3.402] | 2.895 | 0.962 | **0.933** | 0.970 | 0.974 | 5.646 | 1.518 | 2/7 |
