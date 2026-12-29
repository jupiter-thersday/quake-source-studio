---
name: shallow-rayleigh-structure
description: >-
  5-phase closed-loop methodology and bundled pure-Python Fast Delta Matrix +
  MFT engine for inverting short-period fundamental-mode Rayleigh wave group-
  velocity dispersion curves from near-field earthquake recordings to constrain
  shallow crustal Vs structure (1D global and 4-quadrant end-member models)
  with full-waveform FK validation.
---

# Phase 2 Opt-In: Short-Period Rayleigh Dispersion & Shallow Crustal Vs Structure

> [!CAUTION]
> **STRICT PHASE 2 OPT-IN GATE**: NEVER run this skill automatically during Phase 0 or Phase 1. Activate ONLY after Phase 1 diagnostics show concrete evidence of shallow-structure mismatch (e.g., systematic near-field surface-wave phase lag, strong azimuthal dispersion splitting, elevated local relocation RMS, or suspected basin/loess distortion), the LLM presents these findings to the user, and the user **explicitly approves** velocity re-inversion (`phase2_opt_in_modules.shallow_rayleigh_structure.approved_by_user: true`). Once completed, ask the user before archiving and re-running Phase 1 with the updated model.

## Bundled Indispensable Physics Engine (Zero External Dependencies Beyond NumPy/SciPy)
- **Fast Delta Matrix Dispersion Engine**: [./src/forward_rayleigh.py](./src/forward_rayleigh.py) (validated to `~1e-10 km/s` against analytic Poisson half-space and `4×4` Haskell–Thomson; stable down to `0.5 s`).
- **Multiple Filter Technique (MFT) & Polarization QC**: [./src/mft.py](./src/mft.py).
- **Phase 5 Full-Waveform Closure**: Uses `fk` + `syn` resolved from `~/.config/quake-source-studio/env.json` (open-source alternatives: `CPS surf96/sdisp96`, `disba`, `PyFK`, or `QSEIS`).

## 5-Phase Closed-Loop SOP (Benchmarking Huang et al. 2026, *SRL*)

1. **Phase 1 — Station, Subtle-Clip, Unit & Anchor Audit**:
   - Audit all 3-component local records for dead channels and subtle 24-bit full-scale clipping (even 5 samples touching `-8,385,918` counts).
   - **Unit Reconciliation**: Verify preprocessed local SAC units (`IDEP=6` displacement `m`) vs. `fk/syn` (velocity `cm/s`) on a reference station (`CC > 0.995` after differentiating displacement to velocity).
   - Lock unified source anchor to the finalized **JointFFI slip centroid** `(lat_c, lon_c, z_c, t_c)`.
2. **Phase 2 — Synthetic Source-Effect & Higher-Mode Exclusion Pre-Check**:
   - Compute synthetic FK waveforms using the finalized focal mechanism, depth, and STF duration.
   - Calibrate retrograde elliptical polarization (`Z–H(R)` correlation must be positive) and map the **short-period spectral-notch / 1st higher-mode exclusion zone** (typically `T <= 0.7 s`).
3. **Phase 3 — Real Short-Period Dispersion & 4-Quadrant Segregation**:
   - Extract MFT group-velocity ridges passing retrograde polarization QC.
   - Diagnose any short-period (`0.5–1.3 s`) "upturn" (higher-mode or multipath contamination) and compare **NE / NW / SE / SW 4-quadrant** dispersion against geological basins and P-wave first-1 s morphology clusters.
4. **Phase 4 — Strictly Monotonic 1D Global & 4-Quadrant Occam Inversion**:
   - Enforce **strictly non-decreasing `Vs(z)`** to eliminate unphysical deep velocity reversals and smoothly anchor into mid-crustal baseline (e.g., `15 km`).
   - Tune vertical smoothing by Occam's razor to `WRMS ≈ 1.0` (avoiding `WRMS < 0.7` overfitting) and verify convergence from two distinct starting models.
   - Invert BOTH the region-wide 1D model and **4-quadrant end-member models (`NE/NW/SE/SW`)**.
5. **Phase 5 — Full-Waveform FK Closed-Loop Validation & Publication Figures**:
   - Compute full-waveform FK synthetics across quadrants (always nudging test depths away from exact layer interfaces, e.g., `2.05 / 3.55 km` instead of `2.00 km`).
   - Explicitly decompose any zero-lag phase lag into three physical terms: (a) 1D regional average biased by slow-basin quadrants, (b) **group-only inversion group-vs-phase velocity tradeoff**, and (c) centroid origin-time coupling to a faster reference velocity model.
   - Render standalone 300-dpi publication figures using **PyGMT + Matplotlib** (no PPT collages, no code abbreviations, inward ticks, clean sans-serif typography).
