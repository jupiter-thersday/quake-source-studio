---
name: gcapjoint-point-source
description: >-
  Methodology and essential GMT6 plotting fixes for point-source moment tensor
  and centroid depth inversion with gCAPjoint1.0 (fk + tel4) or open-source
  substitutes (MTUQ / Pyrocko-Grond): interface-safe Green's functions, full
  windowing without cosine edge truncation, linear-L2 near/tel weight balancing,
  full-MT CLVD/DC check, Jackknife uncertainty, and 100% full-waveform 3-in-1
  summary sheets.
---

# Point-Source Moment Tensor & Centroid Depth Inversion (`gCAPjoint1.0`)

## Bundled Indispensable Fixes & Open-Source Substitutes
- **GMT 6 Shift-Fix Plotter**: [./scripts/gcap_plt_local.pl](./scripts/gcap_plt_local.pl) — fixes GMT 6 `pssac` ignoring `-T+t-2` when explicit `<X> <Y>` coordinates are supplied via stdin (without this fix, synthetic waveforms render unshifted by up to 8 s!).
- **Dimensionless `VR (%)` Depth Plotter**: [./scripts/mecherr_vr.sh](./scripts/mecherr_vr.sh) — renders depth vs. `VR (%)` beachball curve (reads `gmt`/`sac` from `PATH` or `$QSS_SEISMO_BIN`/`$QSS_SAC_BIN`).
- **Tool Resolution**: Resolve `gcap`, `tel4`, and `fk.pl` from `~/.config/quake-source-studio/env.json`. Open-source substitutes when `gCAPjoint1.0` is absent: **`MTUQ`** (Python CAP) or **`Pyrocko/Grond`**.

## Mandatory Scientific & Software Guardrails

1. **Input Units & Station Names**: Near-field and teleseismic SAC waveforms MUST be velocity in **`cm/s`**; station codes MUST be **`<= 8` chars** (`<NET2>_<STA5>.{z,r,t}`) due to `cap.h` `char stn[10]`.
2. **Short Relative Prefix for `tel4`**: Fortran `character*80` truncates long paths; ALWAYS `cd` into the Green's root and invoke `tel4` with a short relative output prefix (e.g., `tel_3/g`).
3. **Interface-Safe `fk` Depths**: NEVER run `fk.pl` at an exact velocity-layer boundary (nudge by `+0.05–0.20 km`, then symlink back to nominal integer depth if desired).
4. **Full Wave-Train Windowing**: Set window lengths wide enough so `cap_sub.c`'s 30%-cosine edge taper never truncates direct phases or surface-wave codas (e.g., `75 s` tel P, `85–160 s` tel SH, `220 s` regional SW).
5. **Empirically Balanced Joint Weights**: Because `cap.c` accumulates L2 misfit **linearly** (`rec2 += w * x2`, not `w^2`), first measure single-dataset total misfit (`err_near`, `err_tel`), then compute the weight multiplier `w_near = (f_target / (1 - f_target)) * (err_tel / err_near)` to hit true `~45/55` energy balance.
6. **Clean Passbands & Shift Bounds**:
   - Teleseismic SH strictly `<= 0.09 Hz` (`0.03–0.09 Hz`);
   - Allow adequate teleseismic time shifts (`±6.5 s` P / `±10.5 s` SH) so global travel-time anomalies do not hit the shift ceiling;
   - Constrain regional surface-wave shifts in displacement mode (`±16 s`) to prevent half-cycle skipping.

## Standard Inversion Suite

1. **Pure Near-Field** (`<=500 km` azimuth×distance thinned subset, e.g. `0.03–0.10 Hz`): locks shallow centroid depth and tight dip/rake via near-field radiation pattern.
2. **Pure Teleseismic** (`30°–88°` P + `<=79°` SH): cross-checks depth via `pP/sP` (also verify high-frequency `0.15–0.65 Hz` P depth sensitivity) and total scalar moment.
3. **Empirically Balanced Near + Teleseismic Joint**: primary consensus solution.
4. **Uncertainty & Non-DC Checks**:
   - **Full-MT (CLVD/ISO free)**: confirm `DC%`, `CLVD`, and `ISO` against USGS/GCMT. **Non-DC Tectonic Guard**: If `|ISO| > 15%` or `DC% < 65%` (common in volcanic, geothermal, mining/collapse, or fluid-induced earthquakes), flag immediately to the user and do NOT force a pure double-couple Okada shear model without testing tensile/opening or isotropic (Mogi/compaction) sources!
   - **30-Run Jackknife** (randomly dropping 20% of stations each run): quantify `±1σ` on depth, `Mw`, strike, dip, rake;
   - **Source Duration Scan** (`1.0–5.0 s`, or scaled to `Mw`).
5. **100% Full-Waveform 3-in-1 Sheets**: Produce three separate sheets (Near-Only, Tel-Only, Joint) displaying **depth-VR curve + beachball/parameters + 100% of inverted waveforms** (explicitly labeling zero-weight `w=0` traces — NEVER cherry-pick stations).

## Gate 2 — Lock Consensus Parameters
Save `z_centroid`, `Mw`, `DC%`, `NP_A`, `NP_B`, and Jackknife `±1σ` into `gCAPjoint/final_cap_for_ffi.json` and `workflow_state.json` before advancing to `joint-ffi-inversion`.
