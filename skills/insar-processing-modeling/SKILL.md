---
name: insar-processing-modeling
description: >-
  End-to-end coseismic InSAR methodology for Sentinel-1, NISAR L-band, and LT-1
  using GMTSAR, GAMMA+gww, or open-source substitutes (ISCE2 / ISCE3 / NASA L2
  GUNW / ASF HyP3 / Python okada_wrapper): acquisition window forecasting, blind
  homogeneous & layered (EDGRN/EDCMP) forward modeling, 30-run raw cc_ad
  Delaunay MCF sensitivity unwrapping, raw wrapped-phase residual diagnosis,
  dual (unconstrained + seismology-constrained) MC200, and Asc+Dsc 2D (U, E)
  decomposition.
---

# Coseismic InSAR Processing, Forward Modeling & Constrained MC200

Resolve active SAR & modeling backends from `~/.config/quake-source-studio/env.json` (and read [sar_sign_and_unwrap_guide.md](./references/sar_sign_and_unwrap_guide.md) for wavelengths & ground-to-satellite LOS sign conventions).

## Open-Source Zero-Commercial Execution Playbooks (No GAMMA / No MATLAB Required)

When commercial `GAMMA` or `MATLAB` is absent in `~/.config/quake-source-studio/env.json`, execute the exact same scientific pipeline using these open-source drop-ins:
1. **Zero-GAMMA NISAR L-Band (`NASA L2 GUNW` or `ISCE3`)**:
   - **Fastest (Zero Local RSLC Processing)**: Download official NASA **`NISAR_L2_PR_GUNW`** HDF5 from ASF. Read `/science/LSAR/GUNW/grids/frequencyA/{unwrappedPhase, coherenceMagnitude, connectedComponents}` and interpolate radar-grid look vectors from `/science/LSAR/GUNW/metadata/radarGrid/`. Mask `connectedComponents == 0` and low-coherence pixels (`coherenceMagnitude < 0.20`), convert phase $\Delta\phi$ to LOS meters ($\Delta\phi \cdot \lambda / 4\pi$, verifying sign convention against uplift = positive!), and apply far-field plane+DEM detrending.
   - **Full Local Processing**: Run NASA open-source **`ISCE3`** on `RSLC` pairs, applying the same raw-coherence masking discipline before unwrapping.
2. **Zero-GAMMA Sentinel-1 / ALOS-2 (`GMTSAR` / `ISCE2` / Cloud `ASF HyP3` & `COMET LiCSAR`)**:
   - Use **`GMTSAR`** (primary open-source engine) or **`ISCE2` (`topsApp.py`)** locally; or order on-demand unwrapped GeoTIFF + look-vector (`lv_theta`, `lv_phi`) bundles from **ASF HyP3** / **COMET LiCSAR** when local disk/SAR software is unavailable.
3. **Zero-MATLAB Okada, MC200 & Layered Crust**:
   - Use Python **`okada_wrapper`** (`dc3dwrapper`, matches MATLAB `okada85` / `GBIS disloc` to `1.7e-9`) or pure NumPy/SciPy vectorized `okada85` with `scipy.optimize.least_squares` + Cholesky-correlated far-field noise perturbations to run the full 200-trial MC200 completely in Python.
   - Use open-source Fortran **`EDGRN 2.0 / EDCMP 2.0`** (or **`Pyrocko/Fomosto` `PSGRN/PSCMP`**) for layered shallow-sediment amplification tests.

## 1. Pre-Event Staging, Network Rules & Blind Forward Modeling

1. **Detectability, Disk Budget & Multi-Event Contamination Check**:
   - Confirm InSAR detectability from Phase 0 priors `(Mw, depth, onshore)`. Scale AOI padding to `>= max(0.5°, 2 × fault_length)`.
   - **Disk Space Guard**: If `workdir_disk_free_gb < 100 GB` in `~/.config/quake-source-studio/env.json`, automatically prefer cloud **`NASA NISAR L2 GUNW`** / **`ASF HyP3`** over downloading multi-scene raw RSLC/SLC archives.
   - **Multi-Event / Aftershock Contamination Guard**: Before inverting any interferogram, check the seismic catalog for significant foreshocks or aftershocks ($M_w \ge M_{\text{main}} - 1.5$) occurring inside the pre-to-post SAR acquisition window; if present, explicitly model or note multi-event / early-afterslip contributions rather than attributing all deformation to the mainshock alone.
   - **Low-Latitude L-Band Ionosphere Guard**: When processing L-band SAR (NISAR / LT-1 / ALOS-2) in low-latitude or equatorial ionospheric anomaly regions, inspect for long-wavelength ionospheric ramps and apply split-spectrum ionospheric correction (or verify `GUNW` ionospheric layer) before detrending.
2. **Query SAR Windows & Network Proxy Rule**: Check Sentinel-1 (CDSE/ASF), NISAR (NASA CMR + DCOP schedule), and LT-1 frame overlap; pre-stage Copernicus GLO-30 WGS84 ellipsoidal DEM, pre-event SLCs, and `AUX_RESORB` orbits. If a local proxy causes TLS timeouts on `urs.earthdata.nasa.gov` or CloudFront presigned URLs, explicitly bypass proxy (`NO_PROXY` / direct connection) for Earthdata/CloudFront downloads.
3. **Large-Magnitude ($M_w \ge 6.5$) & Strike-Slip Guards**:
   - For $M_w \ge 6.5$ surface-rupturing earthquakes where near-fault C-band phase decorrelates, complement D-InSAR with **SAR Pixel Offset Tracking (POT)** (range + azimuth offsets) and L-band SAR (NISAR / ALOS-2 / LT-1).
   - For N–S striking strike-slip faults, remember polar-orbit SAR is nearly blind to N–S motion ($|l_N| \approx 0.10\text{–}0.13$): prioritize azimuth offsets / GNSS alongside ascending+descending LOS.
4. **Blind Homogeneous + Layered Forecast & Single-Variable Sensitivity**: Drive both conjugate pure-seismic finite-fault planes (`NP_A`, `NP_B`) through Okada AND layered `EDGRN/EDCMP`, and quantify sensitivity to `depth_km` ($\propto 1/z^2$), `Mw`, `inc_deg`, and $\nu$.

## 2. D-InSAR Processing Guardrails

### A. Sentinel-1 C-Band (`GMTSAR` / `ISCE2`)
- **Acquisition**: Switch to **CDSE OData per-file HTTP 206 resume** (pulling only `manifest.safe` + VV `.xml`/`.tiff`, cutting download size 50%) whenever ASF sync lags.
- **GMTSAR TOPS Redlines**:
  - **NEVER enable `shift_topo = 1`** on Sentinel-1 TOPS (`offset_topo` fails and corrupts DEM alignment).
  - For quantitative inversion over low-coherence cores, prefer robust **`8×2` multilook, `filter_wavelength = 200 m`, `dec_factor = 2`, `threshold_snaphu = 0.10`** over noisy `4×1 / 0.06` (which admits speckle and drops 1 full C-band fringe `~28 mm`).
  - Correct GMTSAR `-360°` longitude offset in `SAT_look` to produce pixel-exact `look_{e,n,u}_ll.grd`.
- **Troposphere**: When GACOS is within its 3-day latency window (or ERA5 within 5 days), mask the epicentral zone (`20–25 km`) and fit an empirical far-field plane + DEM linear model $\Delta\text{LOS} = ax + by + c + kh$ (0-day latency).

### B. NISAR L-Band (`GAMMA + gww` or Open-Source `ISCE3` / `GUNW`)
- Download `PR`/`UR` `RSLC` via direct presigned CloudFront URLs (avoiding proxy TLS timeouts) with chunked resume and mandatory MD5 verification.
- In `GAMMA + gww`: `par_NISAR_RSLC` → near-square multilook (`RLKS=3, AZLKS=6`, ~27×28 m) → `SLC_coreg.py` + `base_orbit` → `SLC_diff_intf` + raw `cc_ad(3,9,0)` → 3-pass `adf` (`0.3/64`, `0.4/32`, `0.5/16`) → `mcf` → `quad_fit` model 3 excluding 10 km epicentral circle.
- **CRITICAL REDLINE — 30-Run Raw `cc_ad` Sensitivity Unwrap**:
  - Three-pass `adf` artificially inflates `adf_cc` near `1.0` inside decorrelated cores, causing unmasked branch-cut jumps.
  - Scan **`adf1/2/3 × raw cc_ad ∈ {0.15, 0.20, 0.25, 0.30, 0.35} × mcf mode {0 (filled), 1 (Delaunay)}`** (30 runs).
  - Prefer **Delaunay MCF (`mode 1`)** across the raw `cc_ad` mask and form the **18-member robust ensemble median** (masking pixels with `P90 - P10 >= 15 mm` or `raw cc_ad < 0.20`) as the authoritative inversion input.

## 3. Wrapped-Phase Diagnosis, Dual MC200 & 2D Decomposition

1. **Bypass Unwrapping First**: Subtract forward wrapped phase directly from raw wrapped interferogram and inspect circular resultant length $R = |\langle e^{i(\phi_{\text{obs}}-\phi_{\text{mod}})}\rangle|$ plus 2D positive/negative deformation volumes before blaming SNAPHU/MCF.
2. **Spatial Noise Covariance & Dual MC200**:
   - Fit far-field isotropic covariance $(\sigma_{\text{corr}}, L_c, \sigma_{\text{nug}})$ and generate 200 Cholesky-correlated noise perturbations.
   - Always run **both** an **Unconstrained Exploratory MC200** (exposes global optimum and `E0–Rake` / `W–Slip` tradeoffs) and a **Seismology-Constrained MC200** (constraining `Strike/Dip/Rake` around CAP + SKHASH consensus so single-track LOS cannot convert vertical subsidence into fake strike-slip).
3. **Ascending + Descending 2D `(U, E)` Decomposition**: When both orbital tracks exist, invert them jointly and solve the `2×2` linear system for vertical (`U`) and East–West (`E`) displacement using pixel-wise `(lE, lU)`.

## 4. Mandatory InSAR Visualization Standards
- Multi-panel Obs / Forward / Residual maps MUST share **one symmetric colorbar with `0` strictly mapped to pure white** (`TwoSlopeNorm(vcenter=0)`).
- Plot multi-resolution downsampled data as **bounded Voronoi areal polygons** (`PolyCollection`), never sparse scatter dots.
- Export downsampled `lon, lat, los_m, look_e, look_n, look_u` tables to `JointFFI/Data/SAR/` for joint finite-fault inversion.

## Gate 3 — Verification Checklist
- [ ] Raw `cc_ad` sensitivity ensemble spread (`P90 - P10`) & far-field Std (`mm`) verified.
- [ ] Raw wrapped-phase residual check & layered `EDGRN/EDCMP` sediment test completed.
- [ ] Unconstrained AND seismology-constrained MC200 (`9×9` tradeoff matrix + `Obs vs Fwd`) generated.
