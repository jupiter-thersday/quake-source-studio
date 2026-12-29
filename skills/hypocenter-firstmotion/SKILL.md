---
name: hypocenter-firstmotion
description: >-
  Phase 1 Core methodology for precise P-wave first-arrival picking and
  first-motion polarity (U/D) picking on raw/causal waveforms (zero-phase
  filtering strictly forbidden for polarity), multi-distance NonLinLoc
  hypocenter relocation (100/150/200/350 km), Pn-Pg nucleation depth, and
  SKHASH v1.1.4 first-motion focal mechanisms with 1-20 km depth stability tests.
---

# Phase 1 Core: Precise P-Arrival & Polarity Picking, Relocation & First-Motion Mechanism

> [!IMPORTANT]
> **Precise P-wave first-arrival picking AND P-wave first-motion polarity picking (`U`/`D`) are MANDATORY Phase 1 Stage 1.1 tasks** whenever local/regional waveforms exist. By contrast, pre-P 1 s waveform morphology clustering (`pre-p-waveform-cluster`) belongs strictly to Phase 2 and MUST NOT be auto-run here.

## Bundled Indispensable Assets & Open-Source Backends
- **NonLinLoc (Linux x86_64 binaries)**: bundled at `./bin/{Vel2Grid,Grid2Time,NLLoc}`.
  - **Linux `glibc` Compatibility Fallback**: Check `nlloc_abi_status` in `~/.config/quake-source-studio/env.json`. If a legacy cluster hits a `GLIBC` mismatch, compile `NonLinLoc` from source (`cmake .. && make`) or fall back cleanly to open-source **`HYPOINVERSE (hyp1.40)`** / `HypoDD` / pure-Python `ObsPy+SciPy` 1D grid search.
- **SKHASH v1.1.4**: resolved from `~/.config/quake-source-studio/env.json` (isolated `numpy < 2` Conda env; falls back cleanly to `--use_fortran False` or `HASH`/`FOCMEC`).

## 1. Mandatory Phase 1 Precise P-Arrival & First-Motion Polarity Picking

1. **ZERO-PHASE FILTER PROHIBITION FOR POLARITY (`U`/`D`)**:
   - **NEVER apply zero-phase filtering (`filtfilt`) before reading P-wave first-motion polarity!** Acausal sidelobes leak backward ahead of the onset and can flip weak real polarities (`U <-> D`), especially for small events ($M_w < 4.5$) or large-event weak nucleation phases.
   - Always pick polarity on **raw unprocessed `HHZ` counts** (or, only if high-frequency noise strictly requires it, a **strictly causal** minimum-phase filter).
2. **Multi-Picker Cross-Audit & Precise Onset Refinement**:
   - Combine available picks: manual `saclst kstnm a ka`, ML pickers (`POSE`, `EQTransformer`, `SeisBench`), Maeda AIC, and the zero-dependency `2–12 Hz` amplitude threshold (`max(12 × nrms, 0.015 × max(|seg|))` over `[-3, +65 s]`).
   - Quantify `User − Method` median bias & MAE; watch for the **"~5% full-amplitude visual threshold" late-pick bias** (`+145–180 ms`) and refine ambiguous/outlier onsets via 1-station-per-row dual-panel zoom plots (`[A-1, A+1]` + `[A-1, 0.25]`).
   - *Text-Only CLI Agent Fallback*: If the host agent lacks vision, export the high-resolution zoom PDF atlas + editable CSV (`station, auto_a, refined_a, polarity_UD`) for rapid user review.
   - Standardize polarities (`EPU1`/`EPD1` → `U`/`D`) and verify **`0.000000 s`** conversion agreement across pick table, NLLoc `.obs`, waveform plots, and SKHASH input.
3. **Diagnostic Hand-Off to Phase 2 (Observation Only — Do NOT Auto-Run)**:
   - While auditing Phase 1 near-field onsets (`<=100 km`), simply note whether a substantial fraction of stations exhibit complex pre-pulse peaks/turnbacks/zero-crossing oscillations; if so, record the evidence to propose `pre-p-waveform-cluster` to the user after Phase 1.

## 2. Multi-Distance NonLinLoc Relocation & `Pn–Pg` Nucleation Depth

1. **Monotonic 1D Velocity Guard**: Verify `Vp(z)` is strictly non-decreasing before running `Vel2Grid` / `Grid2Time`.
2. **Distance-Cutoff Ladder (`100 / 150 / 200 / 350 km`)**:
   - Pure-`Pg` subsets (`<=150–200 km`) usually deliver the cleanest horizontal epicenter and lowest RMS without Moho-depth tradeoff.
   - `350 km` subsets incorporate `Pn` and can bias depth/epicenter if true Moho depth differs from the 1D model.
3. **`Pn–Pg` Nucleation Depth**: At crossover/post-crossover distances (`~180–260 km`), invert `t_Pg − t_Pn` differential times to constrain initiation depth while reporting Moho-depth tradeoff.

## 3. SKHASH First-Motion Mechanism & Depth Sensitivity Suite

- **Use 100% of Valid Stations**: Do NOT drop inconvenient stations; compute one preferred whole-network mechanism.
- **Local-Network Gap Guard**: For subsets `<= 200 km`, set `$max_pgap = 90` (default `60°` rejects valid local-network solutions with `70°–88°` takeoff gaps).
- **10-Depth Stability Test**: Sweep `z = 1, 2, 3, 4, 5, 6, 8, 10, 15, 20 km`, recording Quality grade (`A–D`), polarity misfit %, and Kagan angle relative to preferred depth.
- **100% Polarity Overlay**: Plot ALL valid polarities onto every candidate mechanism (SKHASH, gCAPjoint, USGS, CENC, InSAR MC200) and tabulate exact polarity match % + Kagan angles.

## Validation Checklist
- [ ] All polarities (`U`/`D`) verified on raw or strictly causal waveforms (zero `filtfilt` contamination).
- [ ] Zero-drift (`0.000000 s`) agreement verified across pick table, NLLoc `.obs`, and SKHASH inputs.
- [ ] `100 / 150 / 200 / 350 km` NLLoc epicenters & SKHASH `1–20 km` stability documented.
- [ ] Preferred relocated **hypocenter** `(lat, lon, sdep, origin_utc)` locked into `workflow_state.json`.
