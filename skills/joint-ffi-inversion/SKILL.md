---
name: joint-ffi-inversion
description: >-
  Methodology and indispensable bundled ffi_lib enhancements for finite-fault
  rupture inversion (teleseismic-only, near+teleseismic, and tri-/quad-source
  seismic + InSAR) using JointFFI (MATLAB) or open-source USGS WASP: buried-fault
  damping, scale-invariant Laplacian normalization, causal pre-padded filtering,
  Tel_shift deadlock unlock, strict hypocenter anchoring, L-curve tuning, 1:1
  slip maps, and 100% waveform 3-in-1 dashboards.
---

# Multi-Source Finite-Fault Rupture Inversion (`JointFFI` / Open-Source `WASP`)

## Bundled Indispensable Assets (Always Loaded First for `JointFFI`)
- **5 Source-Level MATLAB Fixes**: [./resources/ffi_lib/](./resources/ffi_lib/)
  1. `gen_Green_sub_varseg_tel.m` — row-depth cached `green3` (~16× speedup) + `dt = 0.05 s` STF accuracy.
  2. `gen_inv_mat_tel_varseg_nontdly.m` — 4th-order steep causal filter with `20 s` pre-padding, phase-separate P/SH windows, and **`fpar.Tel_shift` causal onset unlock**.
  3. `gen_inv_mat_cat_wtL_mseg.m` — scale-invariant Laplacian normalization (fixes native `Gsum0 + 1` causing 7.25× overdamping on dense moderate-earthquake grids) + `catbdry = 9` 4-edge buried damping.
  4. `gen_inv_mat_cat_tmsmooth_mseg.m` — temporal smoothing fix.
  5. `gen_Green_sub_mseg_Okada.m` — cross-verified subfault Okada static Green's functions (`okada85.m`).
- **Permanent JB Travel-Time Reference Tables**: [./resources/jb_ref/](./resources/jb_ref/) (`jb.ptime`, `jb.stime`, `jb.table`).
- **Open-Source Substitute Playbook (No MATLAB License → USGS `WASP`)**:
  - When `matlab` is unavailable in `~/.config/quake-source-studio/env.json`, use open-source **USGS `WASP`** (Python/Fortran simulated-annealing finite-fault inversion supporting teleseismic body/surface waves, strong-motion, GNSS, and InSAR).
  - Preserve ALL core physical rules identically in `WASP`: anchor the hypocenter at the relocated initiation point `(lat, lon, depth)`, construct the target-region 1D `vel_model.json` from Stage A, cap teleseismic SH `<= 0.09 Hz` (or lower for $M_w \ge 7.0$), enforce buried vs. surface-rupturing top-edge bounds, feed the exact same downsampled InSAR LOS + `(lE, lN, lU)` table, and test both conjugate planes (`NP_A`, `NP_B`) + L-curve regularization.

## Mandatory Guardrails

1. **MATLAB Path Order (`JointFFI` backend)**: Always prepend `./resources/ffi_lib` ahead of `fft/matlab_bin`, add `fft/local/bin` (for `green3`) to `PATH`, and add `okada85.m` to MATLAB path.
2. **Strict Hypocenter Anchoring**: `(Slat, Slon, sdep)` MUST be the **relocated rupture initiation point (hypocenter)** — NEVER substitute an InSAR peak or slip centroid.
3. **Magnitude-Adaptive Fault Grid, Multi-Segment Geometry & `catbdry`**:
   - Scale fault length/width, subfault size, rupture duration, and passbands dynamically from the Gate 0 prior `Mw` (`magnitude_and_tectonic_scaling.md`) — NEVER reuse an $M_w\ 5.5$ `8×6.4 km` grid for an $M_w\ 7.0$ earthquake!
   - For $M_w \ge 6.5$ earthquakes showing bent surface traces, step-overs, or dual-plane aftershocks, configure **multi-segment fault geometry** rather than forcing a single planar rectangle.
   - Use **`catbdry = 9`** (4-edge zero-slip damping) for buried faults; switch top edge to free (**`catbdry = 1`**) for confirmed surface-rupturing earthquakes. Always verify top row does not accidentally breach `z = 0` on blind faults or land on an exact `fk` layer interface.
4. **Unbiased Depth Scans**: NEVER reuse one depth's `fort.1` across trial depths; re-align `fort.1` independently with point-source `green3` at every depth.
5. **Unlock NNLS Causal Onset Deadlock**: Set **`fpar.Tel_shift`** scaled to expected rupture onset propagation lag (e.g., `+0.25–0.35 s` for compact $M_w\ 5.0–6.0$; wider for larger events) so outward propagation delay (`dist / vr`) does not lock all teleseismic phases in non-negative least squares.
6. **Near-Field `fk3.2` Naming & SH Band Cap**:
   - Near-field `fk3.2` Green's files MUST be named `<dist>.0_0.0.grn.<0..8>` for `find_FKdistary`.
   - Teleseismic SH MUST remain `<= 0.09 Hz` (and lower, e.g., `<= 0.04–0.06 Hz` with longer windows `90–300 s`, for $M_w \ge 6.5$).
7. **Parallel Memory Guard**: Run multi-geometry suites **sequentially** with `parpool('local', N)` capped at `recommended_matlab_workers` (`<= 32`) from `~/.config/quake-source-studio/env.json`, reusing cached `Gmat`.
8. **Zero-Error Plotting (All Faulting Styles)**:
   - **Quiver Slip-Sense Verification**: In `matplotlib` `ax.quiver(..., angles='uv')` over flipped-depth `imshow`, `+V` points UP on screen and `+U` points RIGHT along strike. Always verify mathematically against the inverted rake: **reverse/thrust (`30° < rake < 150°`) → UP (`+V`)**, **normal (`-150° < rake < -30°`) → DOWN (`-V`)**, **left-lateral (`rake ≈ 0°`) → ALONG strike (`+U`)**, **right-lateral (`rake ≈ ±180°`) → OPPOSITE strike (`-U`)**.
   - **1:1 Physical Aspect**: Main slip distribution plot MUST enforce `ax.set_aspect('equal')`.
   - **100% Waveform Transparency**: 3-in-1 dashboard (slip map + STF + waveforms) MUST show 100% of inverted traces.

## Standard Progression & Five-Point Sanity Audit
1. Run pure teleseismic (`datatype='2'`) → near+teleseismic (`datatype='2.5'`, zero-shift near-field velocity `m/s`) → tri-/quad-source Tel+SM+InSAR (`datatype='2.5.6'`, sweeping `w6` & smoothing on L-curve) across BOTH conjugate planes (`NP_A`, `NP_B`) at the same locked hypocenter.
2. Check all 5 physical sanity criteria before locking the final showcase model:
   - [ ] Border slip ratio `edgeR <= 0.05`.
   - [ ] `Mw` agrees with CAP/InSAR within physical tolerance; STF returns cleanly to zero (`T90`).
   - [ ] Blind seismic-only model cross-predicts observed InSAR positively on the preferred fault plane.
   - [ ] Upward-thrust quiver check & `1:1` equal-aspect pixel ratio verified.
   - [ ] 100% of teleseismic, near-field, and bounded-Voronoi InSAR fits plotted with unified zero-white colorbars.
