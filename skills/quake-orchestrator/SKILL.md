---
name: quake-orchestrator
description: >-
  Master 3-phase orchestrator for Linux x86_64 earthquake source parameter and
  coseismic InSAR research: Phase 0 (prior review, data inventory, download,
  preprocessing & data-driven LLM Gate 0 plan), Phase 1 (core inversions
  starting with precise P arrival & polarity picking through joint FFI &
  reporting), and Phase 2 (LLM-diagnosed, user-approved specialty modules).
---

# Quake Orchestrator — 3-Phase Data-Driven Workflow Controller

## Optional One-Time Host Init (New Linux x86_64 Machine Only)
Do **NOT** scan the machine on every earthquake. Only activate `quake-env-bootstrap` when `~/.config/quake-source-studio/env.json` does not exist yet, after software migration, or when selecting an open-source substitute (`GAMMA -> GMTSAR/ISCE3/GUNW`, `MATLAB -> WASP/okada_wrapper`).

---

## Phase 0 — Prior Review, Data Preparation & Data-Driven LLM Planning (**Gate 0**)

**Objective**: Understand the current state of research on this earthquake, assemble and clean ALL available datasets first, and let the LLM design Phase 1 based on **actual measured data quality and distribution** rather than blind magnitude guesses.

1. **0.1 Event & Literature Baseline**:
   - Gather priors from user input and/or web/agency lookup (USGS ComCat, GCMT, CENC, EMSC, academic rapid reports, regional active-fault & crustal-structure literature).
   - Record preliminary `(origin_utc, lat, lon, depth_km, Mw/Ms)`, preliminary focal mechanism, tectonic setting (onshore/offshore, crustal/subduction/deep/volcanic), reported surface rupture, and notable foreshocks/aftershocks.
2. **0.2 Data Availability Inventory**:
   - Inventory local near-field/strong-motion waveform folders, instrument responses (`SAC_PZ`/`StationXML`), existing picks/polarities, regional catalogs, open FDSN teleseismic/regional stations, and SAR acquisition archives/schedules (Sentinel-1, NISAR, LT-1).
   - Check working disk free space (if `< 100 GB`, plan cloud `NISAR L2 GUNW` / `ASF HyP3` instead of local multi-scene RSLC/SLC).
3. **0.3 Target-Region 1D Model, Data Download & Preprocessing** → activate `seismic-data-prep-qc`:
   - Build target-region 6-format 1D velocity model (`literature -> CRUST1.0/LITHO1.0 -> IASP91/AK135`, adding a seawater layer if offshore).
   - Download available FDSN teleseismic/regional waveforms and pre-stage pre-event SAR metadata/DEM/orbits.
   - Run true ADC clipping/dead-channel detection, instrument-response verification, **15-band narrow-band SNR spectral audit**, and azimuth×distance distribution audit.
4. **0.4 Data-Driven LLM Strategy Decision (**Gate 0**)**:
   - Combine [magnitude_and_tectonic_scaling.md](./references/magnitude_and_tectonic_scaling.md) with **measured Phase 0 audit metrics** (actual station counts, azimuth gap, clipping rate, SNR microseism peak, SAR coherence/revisit, active open-source backends from `env.json`).
   - Populate `event_config.yaml` from [event_config.template.yaml](./resources/event_config.template.yaml) and present the concrete **Phase 1 Execution Plan** to the user for sign-off (e.g., exact enabled modules, passbands, fault grid, `catbdry`, and any data-gap fallback such as teleseismic-only + cloud `GUNW`).

```text
<event_dir>/
├── event_config.yaml            # Phase 0 priors, data audit metrics & LLM-approved Phase 1 plan
├── workflow_state.json          # Stage status & locked physical anchors (hypocenter vs centroid)
├── velocity_model/              # Synchronized 1D models for THIS target region
├── raw_data/{tel,reg,local}/    # Downloaded / user-supplied waveforms & responses
├── FirstMotion/                 # Phase 1: precise P picks & polarities, NonLinLoc, Pn-Pg, SKHASH
├── gCAPjoint/                   # Phase 1: point-source MT & centroid depth
├── JointFFI/                    # Phase 1: pure-seismic & multi-source finite-fault inversion
├── InSAR_Forward/               # Phase 1: blind & updated Okada / layered EDGRN-EDCMP forward
├── InSAR_Process/               # Phase 1: Sentinel-1 / NISAR / LT-1 D-InSAR, MC200, 2D (U, E)
├── P_first1s/                   # Phase 2 (Opt-In ONLY): raw [t_fix - 1, t_fix) pre-P clustering
├── shallow_rayleigh_inversion/  # Phase 2 (Opt-In ONLY): Rayleigh Vs velocity re-inversion
├── figures/                     # Publication-grade figures (PNG + PDF)
├── docs/                        # Comprehensive Markdown / HTML / PDF / DOCX reports
└── scripts/                     # Event-specific execution scripts & logs
```

---

## Phase 1 — Core Source & Coseismic Deformation Inversion Pipeline

Run only the modules approved at Gate 0, progressively as data arrives:

1. **Stage 1.1 — Precise P-Wave Arrival & First-Motion Polarity Picking, Relocation & SKHASH** → `hypocenter-firstmotion`
   - **Mandatory Phase 1 Core (when local/regional waveforms exist)**: Perform **precise P-wave onset picking** (multi-picker audit + refined onset) and **precise P-wave first-motion polarity picking (`U`/`D`) on raw or strictly causal waveforms ONLY (NEVER zero-phase `filtfilt`!)**.
   - Run NonLinLoc multi-distance (`100/150/200/350 km`), `Pn–Pg` nucleation depth, and whole-network `SKHASH` + `1–20 km` depth stability test.
2. **Stage 1.2 — Point-Source Moment Tensor & Centroid Depth** → `gcapjoint-point-source`
   - Run near-only, teleseismic-only, empirically balanced joint CAP (or `MTUQ`/`Grond`/W-phase), full-MT DC/CLVD/ISO check, Jackknife, and 100% waveform 3-in-1 sheets.
   - **Gate 1**: Lock **relocated hypocenter** `(Slat, Slon, sdep)` and consensus conjugate planes (`NP_A`, `NP_B`) into `workflow_state.json`.
3. **Stage 1.3 — Pure-Seismic Finite-Fault & Blind InSAR Forecast** → `joint-ffi-inversion` → `insar-processing-modeling`
   - Invert both conjugate planes with `ffi_lib`-enhanced `JointFFI` (or open-source `WASP`); compute blind homogeneous + layered `EDGRN/EDCMP` LOS predictions.
4. **Stage 1.4 — Real InSAR Processing, Masked Unwrap & Dual MC200** → `insar-processing-modeling`
   - Verify catalog for strong aftershocks ($M_w \ge M_{\text{main}} - 1.5$) in the SAR window; process Sentinel-1 / NISAR / LT-1 (or open-source `GUNW`/`HyP3`), run raw `cc_ad` Delaunay MCF sensitivity unwrapping, raw wrapped-phase residual diagnosis, dual (unconstrained + seismology-constrained) MC200, and 2D `(U, E)` decomposition.
   - **Gate 2**: Confirm masked InSAR product, noise covariance, and constrained geometry.
5. **Stage 1.5 — Multi-Source Joint Finite-Fault Inversion** → `joint-ffi-inversion`
   - Jointly invert Tel + SM + InSAR anchored strictly at the **relocated hypocenter**, sweeping `w6` & smoothing on the L-curve.
6. **Stage 1.6 — Multi-Agency Reconciliation & Phase 1 Comprehensive Report** → `quake-report-publisher`

---

## Phase 2 — LLM-Reviewed, User-Approved Deepening Modules (**STRICTLY OPT-IN**)

> [!IMPORTANT]
> **NEVER run Phase 2 modules automatically during Phase 0 or Phase 1.** At the end of Phase 1 (or upon noticing clear anomalies during Stages 1.1–1.2), the LLM MUST inspect diagnostic evidence, present a concise rationale to the user, and wait for **explicit user confirmation** before activating:

1. **Module 2A — Pre-P 1 s Waveform Morphology Classification** → `pre-p-waveform-cluster`
   - *Trigger for LLM to propose*: Stage 1.1 precise P-onset review reveals a notable fraction of near-field stations (`<=100 km`) showing weak pre-pulse peaks, turnbacks, or zero-crossing oscillations immediately before the main strong pulse.
2. **Module 2B — Shallow Crustal Vs Velocity Re-Inversion** → `shallow-rayleigh-structure`
   - *Trigger for LLM to propose*: Phase 1 diagnostics reveal systematic near-field surface-wave phase lag, strong azimuthal dispersion splitting, elevated local relocation RMS, or suspected basin/loess low-velocity distortion of shallow source parameters. If approved and completed, ask the user whether to archive Phase 1 (`archive_v1_YYYYMMDD/`) and re-run Phase 1 with the updated velocity model.
