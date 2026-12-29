# Quake Source Studio (`quake-source-studio`)

> A cross-agent (**Antigravity / Claude Code / Gemini CLI**), **Linux x86_64** earthquake source parameter and coseismic InSAR research plugin implementing a strict **3-Phase Data-Driven Workflow (Phase 0 → Phase 1 → Phase 2)** with built-in **open-source software substitution**.

## 3-Phase Architecture

- **Phase 0 — Prior Review, Data Preparation & Data-Driven LLM Planning (`Gate 0`)**
  - Gather existing agency/literature solutions (USGS ComCat, GCMT, CENC, EMSC, regional crustal studies), inventory local & open FDSN/SAR data, build a target-region 6-format 1D velocity model (`literature → CRUST1.0/LITHO1.0 → IASP91/AK135`, plus seawater layer if offshore), run true ADC clip/dead-channel QC & 15-band SNR spectral audits, and let the LLM design the Phase 1 strategy from **real measured data quality and coverage**.
- **Phase 1 — Core Source & Coseismic Deformation Pipeline**
  - **Stage 1.1**: Precise P-wave arrival & first-motion polarity (`U`/`D`) picking (strictly raw or causal waveforms; zero-phase `filtfilt` forbidden for polarity), multi-distance `NonLinLoc` (`100/150/200/350 km`), `Pn–Pg` nucleation depth, and whole-network `SKHASH` (`1–20 km` depth stability).
  - **Stage 1.2**: Point-source moment tensor & centroid depth (`gCAPjoint1.0` or open-source `MTUQ`/`Grond`/W-phase), full-MT `DC/CLVD/ISO` check, Jackknife uncertainty, fixed GMT 6 plots, and 100% full-waveform 3-in-1 sheets.
  - **Stage 1.3–1.5**: Pure-seismic finite-fault inversion (`JointFFI` with bundled `ffi_lib` fixes, or open-source `USGS WASP`) → blind homogeneous + layered (`EDGRN/EDCMP`) InSAR forecast → real Sentinel-1 / NISAR / LT-1 InSAR (`GMTSAR` / `GAMMA+gww` / `ISCE2` / `ISCE3` / cloud `NASA L2 GUNW` & `ASF HyP3`) with 30-run raw `cc_ad` Delaunay MCF sensitivity unwrapping, wrapped-phase residual diagnosis, dual (unconstrained + seismology-constrained) MC200, and 2D `(U, E)` decomposition → hypocenter-anchored multi-source joint finite-fault inversion.
  - **Stage 1.6**: Multi-agency location/mechanism reconciliation (explicitly distinguishing hypocenter / moment centroid / slip centroid / surface InSAR peak) and automated MD / HTML / PDF (`reportlab`) / DOCX publishing.
- **Phase 2 — Strictly Opt-In Deepening Modules (NEVER Auto-Run in Phase 1)**
  - Activated **only** after the LLM reviews Phase 1 diagnostics, presents concrete evidence, and receives explicit user approval:
    - `pre-p-waveform-cluster`: raw unprocessed `[t_fix - 1, t_fix)` pre-P 1 s onset refinement & unsupervised morphology clustering (no premature precursor verdicts).
    - `shallow-rayleigh-structure`: short-period fundamental-mode Rayleigh group-velocity dispersion & strictly monotonic 1D/4-quadrant shallow `Vs(z)` inversion with full-waveform FK closure.

## Skills Included (10 Modular Skills)

| Role | Skill | Purpose |
| :--- | :--- | :--- |
| On-Demand Init | `quake-env-bootstrap` | One-time Linux x86_64 probe (`glibc`, Conda, HPC, disk) + commercial→open-source substitution (`GAMMA → GMTSAR/ISCE3/GUNW`, `MATLAB → WASP/okada_wrapper`), cached to `~/.config/quake-source-studio/env.json` |
| Master Controller | `quake-orchestrator` | 3-phase controller, `event_config.template.yaml`, magnitude/tectonic scaling guide, gates & archiving |
| Phase 0 | `seismic-data-prep-qc` | Target-region 6-format velocity models, FDSN/offline download, clip/SNR audit, azimuth×distance thinning |
| Phase 1 Core | `hypocenter-firstmotion` | Causal/raw P-arrival & polarity picking, bundled Linux x86_64 `NonLinLoc`, `Pn–Pg` depth, `SKHASH` |
| Phase 1 Core | `gcapjoint-point-source` | `gCAPjoint1.0` / `MTUQ` / `Grond`, bundled GMT 6 `gcap_plt_local.pl` & `mecherr_vr.sh`, 100% waveform 3-in-1 |
| Phase 1 Core | `insar-processing-modeling` | Sentinel-1/NISAR/LT-1 (`GMTSAR`/`GAMMA`/`ISCE2`/`ISCE3`/`GUNW`/`HyP3`), raw `cc_ad` MCF, Okada/EDGRN, dual MC200 |
| Phase 1 Core | `joint-ffi-inversion` | `JointFFI` (bundled `ffi_lib` 5 source fixes + `jb_ref`) or `USGS WASP`, hypocenter anchor, 1:1 slip & 3-in-1 |
| Phase 1 Core | `quake-report-publisher` | Multi-agency reconciliation, terminology/figure QA, 12-chapter template, MD/HTML/PDF/DOCX export |
| Phase 2 Opt-In | `pre-p-waveform-cluster` | Raw `[t_fix - 1, t_fix)` 150-window noise-null unsupervised clustering into intuitive morphology types |
| Phase 2 Opt-In | `shallow-rayleigh-structure` | Bundled pure-Python Fast Delta Matrix + MFT engine, strictly monotonic shallow `Vs(z)`, FK closed-loop |

## Installation

### Antigravity (CLI / IDE)
Clone or copy into your global plugins folder (auto-discovered and enabled by default):
```bash
git clone https://github.com/jupiter-thersday/quake-source-studio.git ~/.gemini/config/plugins/quake-source-studio
```

### Claude Code / Gemini CLI / Project Workspace
- **Claude Code**: Point plugin discovery to this repo (uses `.claude-plugin/plugin.json` + `CLAUDE.md` + `skills/`).
- **Gemini CLI**: Install as an extension (uses `gemini-extension.json` + `GEMINI.md` + `skills/`).
- **Project-local**: Copy into `<project>/.agents/plugins/quake-source-studio/`.

## First-Time Machine Setup (Run Once per Linux x86_64 Host)
```bash
python3 skills/quake-env-bootstrap/scripts/probe_env_and_alternatives.py --save-profile
```
This caches `~/.config/quake-source-studio/env.json` with discovered paths, safe CPU/RAM worker caps, and open-source substitutes. Routine earthquake runs reuse the cached profile without re-scanning.

## License & Third-Party Notices
- Plugin documentation, templates, and original Python utilities are licensed under the **MIT License** (see [LICENSE](./LICENSE)).
- Bundled third-party binaries, lookup tables, and adapted scripts remain under their respective upstream licenses (see [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)).
