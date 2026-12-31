# PHI-FLOW: OpenFOAM vs AIJ Case A Wind-Tunnel Comparison

> **Evidence label:** CFD labelled `CFD_RANS_UNCONVERGED`; experimental side is a **placeholder** data structure (synthetic stand-in), not ingested AIJ/CEDVAL wind-tunnel measurements. This verifies pipeline correctness only — **not** wind-tunnel validation.

## 1. Setup
- CFD solver: OpenFOAM v2406 `simpleFoam`, kOmegaSST RAS
- CFD case: isolated prism, 20.0 m × 10 m × 10 m (H × W × D), domain [-100, 100]² × [0, 100] m
- Reference: U_ref = 8.0 m/s at z_ref = 20.0 m (= H), roughness z0 = 0.5 m
- Experiment reference: AIJ Case A isolated building (Meng & Hibi 1998; Tominaga et al. 2008)
- AIJ data status: synthetic stand-in, not experimental

## 2. Surface pressure coefficient (Cp) — missing CFD surface taps

| Tap | Location (x, y, z) m | Cp experiment | Cp uncertainty | Cp CFD | Cp error | Within uncertainty | Status |
|---|---|---|---|---|---|---|---|
| windward_peak | -5.0, 0.0, 10.0 | 0.720 | 0.040 | n/a | n/a | n/a | missing_cfd_surface_tap |
| leeward_suction | 5.0, 0.0, 10.0 | -0.450 | 0.050 | n/a | n/a | n/a | missing_cfd_surface_tap |
| side_face | 0.0, 5.0, 10.0 | -0.250 | 0.040 | n/a | n/a | n/a | missing_cfd_surface_tap |
| roof | 0.0, 0.0, 20.0 | -0.550 | 0.060 | n/a | n/a | n/a | missing_cfd_surface_tap |

- CFD surface taps missing: 4 / 4

## 3. Wake velocity profiles (CFD wake centerline vs AIJ placeholder)

| x/H | x target (m) | CFD station (m) | offset (m) | wake height (m) | RMSE (m/s) | MAE (m/s) | NRMSE | max err (m/s) | Pearson r | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 40.0 | 40.0 | 0.0 | nan | 2.957 | 2.357 | 0.370 | 5.094 | nan | single_height_wake_only |
| 5 | 100.0 | 90.0 | 10.0 | nan | 2.020 | 1.842 | 0.253 | 2.710 | nan | single_height_wake_only |
| 10 | 200.0 | 90.0 | 110.0 | nan | 1.964 | 1.686 | 0.246 | 2.910 | nan | single_height_wake_only |

## 4. Supplemental — CFD leeward vertical (x = H), shape reference only

- Status: supplemental_cfd_only
- Min CFD U_x: -1.042 m/s at z = 2.0 m

## 5. Acceptance (gate not passed — placeholder data / unconverged CFD)
- Cp within experimental uncertainty: NOT ASSESSABLE (no CFD surface taps saved)
- Wake profile NRMSE <= 10%: NOT CLAIMED (placeholder experiment, single-height CFD wake)
- CFD strict convergence (p_init <= 1e-4, probe drift, 0 bounding): NOT MET (`CFD_RANS_UNCONVERGED`)

## 6. Next steps to reach experimental validation
1. Ingest raw AIJ Case A / CEDVAL wind-tunnel CSVs (surface Cp taps + wake profiles at x/H = 2, 5, 10).
2. Save OpenFOAM surface-pressure sampleDict patches (windward, leeward, side, roof).
3. Re-run OpenFOAM until strict convergence (p_init <= 1e-4, probe-drift check, 0 bounding messages).
4. Add wake sampling planes at x/H = 2, 5, 10 to match experiment.
5. Replace placeholder with measured values; re-run this script; relabel `CFD_RANS_VALIDATED` only after convergence + comparison pass.

---
PHI Lab — Physics Hybrid Integrity Lab, Nigeria. Component-specific architecture · native testbed validation · real-time deployability.