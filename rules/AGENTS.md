---
description: Global operating rules, 3-phase workflow architecture (Phase 0 -> Phase 1 -> Phase 2), dynamic Linux x86_64 routing, and 18 mandatory scientific/software redlines for quake-source-studio.
---

# Quake Source Studio — Global Rules & Redlines (Linux x86_64)

Target platform: **Linux x86_64**. All earthquake source inversion, relocation, first-motion mechanism, InSAR, finite-fault, pre-P clustering, and shallow Rayleigh workflows follow a strict **3-Phase Architecture**:

- **Phase 0 (Prior Research, Data Inventory, Download, QC & Data-Driven LLM Plan — Gate 0)**: Review existing agency/literature studies, audit local & open data availability, download and preprocess waveforms/models/SAR metadata, then let the LLM decide the exact Phase 1 execution strategy based on **measured data quality, station distribution, SNR, and tectonic priors**.
- **Phase 1 (Core Inversion Pipeline)**: Starts with **precise P-wave arrival picking & first-motion polarity picking (`U`/`D`)**, followed by multi-distance relocation + `SKHASH` → point-source MT (`gCAPjoint` / `MTUQ` / W-phase) → pure-seismic FFI & blind InSAR → real InSAR + constrained MC200 → multi-source joint FFI → multi-agency comparison & report.
- **Phase 2 (Strictly Conditional Deepening — NEVER Auto-Run in Phase 1)**: `pre-p-waveform-cluster` (pre-P 1 s morphology classification) and `shallow-rayleigh-structure` (shallow Vs velocity re-inversion) MUST NOT run automatically in Phase 0 or Phase 1. Activate ONLY after LLM reviews Phase 1 diagnostics, presents concrete evidence to the user, and receives **explicit user approval**.

## 1. Progressive Skill Routing

Resolve paths relative to this plugin root (never hardcode user/plugin paths):

| Phase / Role | Task | Skill to Activate |
| :--- | :--- | :--- |
| **On-Demand Init** | **New Linux x86_64 machine / migration / missing tools ONLY (not per event)**: probe OS/glibc/Conda/HPC, select open-source substitutes (`GAMMA -> GMTSAR/ISCE3/GUNW`, `MATLAB -> WASP/okada_wrapper`), cache `~/.config/quake-source-studio/env.json` | `quake-env-bootstrap` |
| **Master Controller** | Orchestrate Phase 0 → Phase 1 → Phase 2, `event_config.yaml`, LLM Gate 0 planning, stage gating, versioned archiving | `quake-orchestrator` |
| **Phase 0** | Target-region 1D velocity model (`literature -> CRUST1.0 -> IASP91`, + seawater layer if offshore), FDSN/offline download, true clip/dead-channel QC, 15-band SNR audit, azimuth×distance thinning | `seismic-data-prep-qc` |
| **Phase 1 Core** | **Precise P-wave arrival & first-motion polarity (`U`/`D`) picking (causal/raw only)**, multi-distance NonLinLoc (`100/150/200/350 km`), `Pn–Pg` depth, SKHASH + 1–20 km depth test | `hypocenter-firstmotion` |
| **Phase 1 Core** | `fk`/`tel4` Green's libraries, `gCAPjoint1.0` (or `MTUQ`/`Grond`) near/tel/joint balanced MT, full-MT DC/CLVD/ISO check, Jackknife, 100% waveform 3-in-1 & fixed GMT 6 plots | `gcapjoint-point-source` |
| **Phase 1 Core** | Sentinel-1 / NISAR / LT-1 InSAR (`GMTSAR` / `GAMMA+gww` / `ISCE2` / `ISCE3` / `GUNW` / `HyP3`), 30-run raw `cc_ad` Delaunay MCF unwrap, wrapped-phase diagnosis, Okada/EDGRN, dual MC200, 2D (U, E) | `insar-processing-modeling` |
| **Phase 1 Core** | `JointFFI` (`ffi_lib`-enhanced) or open-source `WASP` finite-fault inversions (tel, near+tel, seismic+InSAR), hypocenter anchoring, L-curve, 1:1 slip & 3-in-1 plots | `joint-ffi-inversion` |
| **Phase 1 Core** | Multi-agency location/mechanism reconciliation (separating initiation/centroid/slip-peak/InSAR-peak), figure & terminology QA, MD/HTML/PDF/DOCX publishing | `quake-report-publisher` |
| **Phase 2 Opt-In** | **ONLY after LLM review + explicit user approval**: raw unprocessed `[t_fix - 1, t_fix)` pre-P onset clustering into intuitive morphology classes (never auto-run in Phase 1) | `pre-p-waveform-cluster` |
| **Phase 2 Opt-In** | **ONLY after LLM review + explicit user approval**: short-period Rayleigh dispersion & monotonic 1D/quadrant Vs velocity re-inversion + FK closed-loop (never auto-run in Phase 1) | `shallow-rayleigh-structure` |

## 2. Dynamic Environment Resolution (Linux x86_64)

- Resolve Python Conda envs, MATLAB, GMT 6, SAC, `fk`, `gCAPjoint1.0`, `JointFFI`, `SKHASH`, `GMTSAR`, `GAMMA`, `GBIS`/`OKADA`, and active open-source backends from **`~/.config/quake-source-studio/env.json`** (or `$QSS_ENV_PROFILE`).
- Never mix incompatible Conda environments (`skhash` requires `numpy < 2`; keep `gmtsar`, `gamma`, `insar`, `skhash`, `seismo` isolated).
- **Bundled Indispensable Assets**: `hypocenter-firstmotion/bin/{NLLoc,Vel2Grid,Grid2Time}`, `gcapjoint-point-source/scripts/{gcap_plt_local.pl,mecherr_vr.sh}`, `joint-ffi-inversion/resources/{ffi_lib/*.m,jb_ref/jb.*}`, `shallow-rayleigh-structure/src/{forward_rayleigh.py,mft.py}`.

## 3. Mandatory 18 Scientific & Software Redlines

1. **Data-Driven Phase 0 Planning (No Copy-Paste Velocity Models or M 5.5 Defaults)**: NEVER reuse another earthquake's velocity model, fault grid, `catbdry`, or passbands. Complete Phase 0 (prior research + data download/QC/SNR/coverage audit) first, then let the LLM design Phase 1 from both priors and real measured data quality.
2. **Phase 2 Strict Opt-In Discipline**: NEVER auto-run `pre-p-waveform-cluster` or `shallow-rayleigh-structure` during Phase 0 or Phase 1. Only propose them when Phase 1 diagnostics show concrete triggers, and wait for explicit user approval.
3. **Zero-Phase Filter Prohibition for P-Polarity & Pre-P**: NEVER apply zero-phase filtering (`filtfilt`) before picking **P-wave first-motion polarity (`U`/`D`)** or analyzing **pre-P 1 s windows** — acausal sidelobes invert weak first motions and fabricate false precursors. Use raw counts (or strictly causal filters only).
4. **Physical Units Cross-Check**: `gCAPjoint` uses velocity in **`cm/s`**; `JointFFI` teleseismic uses displacement in **`m`**, strong-motion/near-field uses velocity in **`m/s`**; `fk/syn` outputs velocity in **`cm/s`**. Always verify amplitude ratio and waveform correlation on at least one station when bridging codes.
5. **Hard Software Path/Name/Interface Limits**: `gCAPjoint` station names `<= 8` chars (`<NET2>_<STA5>`); run `tel4` with short relative output prefixes (Fortran `character*80`); NEVER place `fk` source depth on an exact 1D layer boundary (nudge `±0.05–0.20 km`); name `JointFFI` `fk3.2` files `<dist>.0_0.0.grn.<0..8>`.
6. **Regional & Tectonic Physics Guards**:
   - **Offshore events**: Include a seawater layer in `tel4`/`fort.2` to model `pwP` reverberations accurately.
   - **Non-DC sources**: Check full-MT `ISO`/`CLVD` before assuming pure double-couple shear (volcanic, geothermal, mining/collapse, fluid-induced events).
   - **InSAR multi-event contamination**: Before inverting an interferogram, check the catalog for significant foreshocks/aftershocks ($M_w \ge M_{\text{main}} - 1.5$) inside the SAR acquisition window.
   - **Low-latitude L-band InSAR**: Check for ionospheric long-wavelength ramps (split-spectrum correction) when processing NISAR/LT-1/ALOS-2 near the equatorial anomaly.
7. **Spectral & Station QC**: Run 15-band narrow-band SNR audit before choosing filter bands (avoid `0.12–0.22 Hz` ocean microseisms); cap teleseismic SH `<= 0.09 Hz` ($t^*_S \approx 4\ \text{s}$) and exclude `>79°` SKS/ScS; detect true ADC saturation/flat-top clipping (including subtle 24-bit full-scale runs) and dead channels; thin dense near-field networks by azimuth×distance for CAP.
8. **CAP Full-Window & Linear L2 Weighting**: Enclose full wave trains without `cap_sub.c` 30%-cosine edge truncation; calibrate near/tel weights empirically using `cap.c`'s **linear** L2 weighting; use bundled `gcap_plt_local.pl` under GMT 6.
9. **JointFFI Enhanced `ffi_lib` First on Path**: Always prepend `joint-ffi-inversion/resources/ffi_lib` ahead of `fft/matlab_bin` (`catbdry=9` for buried faults, scale-invariant Laplacian normalization, 4th-order causal pre-padded filtering, row-cached `green3`, and `fpar.Tel_shift` unlocking NNLS deadlock). Independently re-align `fort.1` at every trial depth during depth scans.
10. **Hypocenter vs. Slip Centroid Separation**: In finite-fault inversion, `(Slat, Slon, sdep)` strictly defines the **rupture initiation point (hypocenter)** — NEVER substitute an InSAR peak or slip centroid.
11. **Parallel Memory & Disk Guard**: Cap MATLAB `parpool` to `recommended_matlab_workers` (`<= 32`) sequentially with `Gmat` cache. When working disk free space `< 100 GB`, recommend cloud `NISAR L2 GUNW` / `ASF HyP3` over raw multi-scene RSLC/SLC processing.
12. **InSAR Processing Integrity**: Disable `shift_topo = 1` on Sentinel-1 TOPS in GMTSAR; prefer CDSE OData HTTP 206 resume when ASF lags; use far-field masked plane+DEM empirical tropo within GACOS's 3-day latency; NEVER mask unwrapping with post-ADF inflated `adf_cc` (use **raw `cc_ad` × Delaunay MCF `mode 1` sensitivity ensemble**); diagnose Obs-vs-Forward in **raw wrapped phase** first.
13. **Single-Track InSAR Non-Uniqueness**: Always run BOTH an unconstrained exploratory MC200 and a **seismology-constrained MC200**, and test layered shallow-sediment amplification (`EDGRN/EDCMP` or `PSGRN/PSCMP`).
14. **Zero-Error Scientific Plotting**:
    - **Quiver Slip-Sense Check (All Faulting Styles)**: With `ax.quiver(..., angles='uv')` over flipped-depth `imshow`, `+V` points UP and `+U` points RIGHT along strike: verify **reverse (`30°<rake<150°`) → UP**, **normal (`-150°<rake<-30°`) → DOWN**, **left-lateral (`rake≈0°`) → `+U`**, **right-lateral (`rake≈±180°`) → `-U`**.
    - **1:1 Physical Aspect**: Main slip maps MUST use `ax.set_aspect('equal')`.
    - **Unified Zero-White Colorbars**: Multi-panel InSAR/residual figures MUST share one symmetric colorbar with **`0` strictly mapped to pure white** (`TwoSlopeNorm(vcenter=0)`).
    - **100% Waveform Transparency**: CAP and finite-fault 3-in-1 plots MUST show **100% of inverted waveforms**.
15. **Pre-P 1 s Clustering Discipline (Phase 2)**: Raw counts strictly before main pulse `[t_fix - 1, t_fix)`, user visual confirmation on `t_fix` (or exported atlas+CSV for text-only agents), and **NEVER declare precursor presence/absence on the user's behalf**.
16. **Shallow Rayleigh Discipline (Phase 2)**: Synthetic source/higher-mode exclusion check first, strictly monotonic Vs profiles, and full-waveform FK closed-loop diagnosing group-vs-phase tradeoff.
17. **Versioned Archiving & Terminology**: Archive prior major outputs to `archive_v*_YYYYMMDD/` before reruns. In Chinese reports, NEVER write `"瞬时破裂"` — use `"短时破裂"` or `"紧凑单脉冲破裂"`.
18. **Human-in-the-Loop Gates & PDF Stability**: Unless running in explicitly requested unattended mode (e.g., `/goal`), pause at: **Gate 0** (Phase 0 data audit & Phase 1 plan), **Gate 1** (Phase 1 hypocenter + CAP lock before FFI), **Gate 2** (InSAR unwrap & constrained MC200 before joint FFI), and **Phase 2 Opt-In Gate** (before `pre-p-waveform-cluster` or `shallow-rayleigh-structure`). Export PDFs via pure-Python `reportlab` / Chromium / `pandoc`, avoiding `weasyprint` under Conda `libpango` ABI conflicts.
