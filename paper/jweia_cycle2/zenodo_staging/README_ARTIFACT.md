# PHI-FLOW — JWEIA Reproducibility Artifact (Option B Staging Package)

> **STATUS: STAGING ONLY — NOT UPLOADED TO ZENODO, NO DOI MINTED, NO GITHUB RELEASE CREATED.**

- **Title:** Fault-Aware Sparse Reconstruction of Urban Wind Fields with Regional Uncertainty Calibration
- **Version:** `0.5.0-prep`
- **Author:** Mohammed Bello Sani, Physics Hybrid Integrity Lab (PHI Lab), Nigeria (`email: TODO_CORRESPONDING_EMAIL`, `ORCID: TODO_ORCID`)
- **Source repository:** https://github.com/Sm-bello/PHI-FLOW (branch `cleanup/v0.5-prep`, branched off tag `v0.4.0`)
- **Licence:** MIT License (`LICENSE`) for code and derived tables. See `dataset/DATASET_LICENSE_AND_PROVENANCE.md` for separate CFD dataset provenance and licence notes.

## Contents
- `.zenodo.json` & `CITATION.cff` — Identical Zenodo/CFF metadata (no DOI assigned yet).
- `LICENSE` — MIT License.
- `code/` — Frozen `v0.5.0-prep` `src/`, `experiments/`, `tests/`, `pyproject.toml`, `requirements.txt`.
- `derived_results/` — Exact CSV/JSON tables behind every figure and table in the JWEIA manuscript (`factorial_2x2x2x2.csv`, `threshold_sweep.csv`, `per_direction_diagnostics.csv`, `ablation_raw_results.json`, `cfd_residual_and_symmetry_audit.json`, `cfd_orbit_holdout/`, `cfd_lodo_v03/`, `cfd_v04_ablation/`, `gci_summary/`, `gci_uniform_summary/`).
- `dataset/` — Separate CFD flow-field archive (`openfoam_quadrant/dir_0..90` + `gci_uniform/`) with its own provenance & licence notice.

## Excluded Intentionally
- Experimental multi-building **Abuja CBD** branch (`exp/abuja-cbd-v0.5`).
- Excluded draft proposal (`docs/polimi-phd-research-proposal.md`) and superseded `v0.2.0` teaser PDF.

## Quick Verification
```bash
PYTHONPATH=code/src python -m pytest -W ignore -v
```
