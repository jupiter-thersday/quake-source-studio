---
name: seismic-data-prep-qc
description: >-
  Methodology and specifications for preparing synchronized 1D velocity models
  (fk, tel4, fort.2, V_model, SKHASH/NLLoc), downloading azimuth-balanced FDSN
  teleseismic/regional waveforms, performing local near-field QC (true ADC
  clipping, dead-channel, response verification), running 15-band narrow-band
  SNR spectral audits to avoid ocean microseisms, and applying azimuth x
  distance uniform station thinning.
---

# Seismic Data Prep, 1D Velocity Models & QC Methodology

Use the `seismo` Python interpreter from `~/.config/quake-source-studio/env.json` (`ObsPy`, `NumPy`, `SciPy`). Write lightweight, event-specific prep scripts following these exact specifications.

## 1. Target-Region 1D Velocity Model Acquisition & Construction

**NEVER reuse another earthquake's regional crust model.** Acquire the velocity structure for `(evla, evlo)` in strict priority order:
1. **Tier 1 (Preferred — Local / Regional Published Model)**: User-supplied 1D model or published crustal profile for the exact tectonic block (via literature/web search, e.g., active-source DSS / receiver-function / ambient-noise profiles). Explicitly check whether the epicentral area has a shallow sedimentary basin, loess, or alluvium cap (`0.2–3.0 km`) vs. exposed crystalline bedrock.
2. **Tier 2 (Global Grid Extraction — `CRUST1.0` / `LITHO1.0`)**: When no local profile is supplied, extract the `1° × 1°` column at `(evla, evlo)` from `CRUST1.0` (including sediment layers `sed1–sed3`, upper/middle/lower crust, and Moho depth) and verify monotonicity.
3. **Tier 3 (Rapid Fallback — `IASP91` / `AK135`)**: For rapid initial teleseismic/regional response (or deep slab earthquakes $z > 60\text{ km}$), start with `IASP91` / `AK135` and refine once local `Pg/Pn` or Rayleigh dispersion data are analyzed.

Once the canonical source layer list is finalized in `event_config.yaml`, emit all 6 synchronized formats (`fk`, `tel4`, `fort.2`, `V_model`, `SKHASH Vp`, `NonLinLoc LAYER`) so elastic rigidity $\mu = \rho V_s^2$ and travel times stay strictly consistent across CAP, JointFFI, NonLinLoc, and SKHASH.
- Read [vmodel_formats.md](./references/vmodel_formats.md) for exact column order, half-space conventions (`0.00` vs `100.00` vs `999.00`), and attenuation (`t*_P = 1.0 s`, `t*_S = 4.0 s`).
- **Interface-Avoidance Rule**: Record every layer interface depth $z_{\text{if}}$; nudge any `fk` trial source depth within `0.05 km` of $z_{\text{if}}$ (e.g., `+0.05–0.20 km`) to prevent `fk` slow convergence or divergence.
- **Offshore Seawater Layer Guard**: For offshore or near-trench earthquakes (`offshore_water_depth_km > 0`), include the top seawater layer ($V_p \approx 1.50\ \text{km/s},\ V_s = 0.00,\ \rho \approx 1.03\ \text{g/cm}^3$) in `tel4` / `fort.2` so teleseismic `pwP` water reverberations do not severely bias centroid/nucleation depth.
- **Monotonicity Rule**: Verify `Vp(z)` / `Vs(z)` is strictly non-decreasing before passing to `NonLinLoc` or `SKHASH`.
- **Regional Path-Specific Crust**: When regional surface waves (`10°–24°`) cross contrasting crustal thicknesses, build path-grouped crust models and drop paths traversing extreme anomalies to avoid cycle skipping.

## 2. Azimuth-Balanced FDSN & Offline Data Acquisition

- **Data Center Flexibility**: Query `EARTHSCOPE` (`IRIS`) by default, supplementing or switching to `GFZ`, `ORFEUS`, `INGV`, `GEONET`, or `NIED` based on event region; if operating in an air-gapped/offline environment, ingest directly from `raw_data/{tel,reg,local}/` without requiring network calls.
- **Magnitude-Aware Sensor Selection**: For $M_w \ge 6.5$, near-field broadband (`HH?`/`BH?`) stations within `50–100 km` frequently clip — prioritize **strong-motion accelerometers (`HN?`/`EN?`)** integrated cleanly to velocity (`m/s`) and check GNSS records.
- **Teleseismic (`30°–88°`)**: Bin candidate `BH?` stations into `36 × 10°` azimuth sectors, keeping up to 5 stations/sector prioritized by backbone networks (`IU, II, G, GE, AU, CN, JP, KR, KZ, KN, AK, US`, excluding `IM` arrays) and sweet-spot epicentral distance `35°–82°` (avoiding upper-mantle triplications `<30°` and core diffraction / `SKS-ScS` contamination `>79°` for SH). Location priority: `00 > "" > 10 > 01 > 20 > 60`.
- **Regional (`10°–24°`)**: Request `[t0 - 60 s, t0 + 1200 s]` with full StationXML responses (extend end time for $M_w \ge 7.0$).

## 3. Waveform Preprocessing, Unit Cross-Check & True Clipping QC

1. **True ADC Clipping & Dead-Channel Detection** (run on raw counts BEFORE response removal):
   - Reject constant/dead traces (`std == 0`).
   - Reject high-gain saturation (`max(|x|) >= 1.30e8`), subtle 24-bit full-scale clipping (`>=4` samples at `|x| >= 8.38e6` with `max <= 8.40e6`), or general flat-top clipping (`>=4` consecutive samples at `>=99.999%` of peak).
2. **Response Removal & Exact Output Units**:
   - Cross-check ObsPy `remove_response` / `attach_paz(tovel=True)` (`water_level=60`, `pre_filt=[0.004, 0.008, f_nyq*0.4, f_nyq*0.48]`) against SAC `transfer` on 1 reference station (require amplitude ratio `1.000 ± 0.005`, `CC > 0.999`).
   - Rotate `-> ZNE -> ZRT`.
   - **Unit Redline**:
     - `gCAPjoint1.0`: velocity in **`cm/s`**, `dt = 0.20 s`, station names strictly **`<= 8` chars** (`<NET2>_<STA5>.{z,r,t}`).
     - `JointFFI` teleseismic: displacement in **`m`**, `dt = 0.10–0.20 s`.
     - `JointFFI` strong-motion / near-field: velocity in **`m/s`**, `dt = 0.10–0.20 s`, `b = 0.0, o = 0.0`, **zero artificial time shift**.
3. **Single-Station L2 Dominance Check**: Reject stations whose distance-scaled peak amplitude deviates outside `[0.25×, 4.0×]` of the network median (prevents one anomalous island station from absorbing 90% of global L2 misfit).

## 4. 15-Band Narrow-Band SNR Spectral Audit

Before choosing ANY inversion passband, compute pre-event noise RMS vs. signal peak across ~15 narrow bands spanning `0.012–3.0 Hz`:
- Explicitly identify the **ocean microseism peak** (`~0.12–0.22 Hz`, strongest in boreal winter).
- **Teleseismic P**: Choose clean high-SNR bands above/below microseism (e.g., `0.04–0.50 Hz`, `0.10–1.00 Hz`, or `0.20–1.00 Hz` for compact moderate events).
- **Teleseismic SH**: Hard upper cap **`<= 0.09 Hz`** (because mantle $t^*_S \approx 4\ \text{s}$ attenuates higher frequencies while microseism shoulder + shear-wave splitting corrupt `>0.10 Hz`).
- **Regional Surface Waves**: Shift to upper-mantle sampling (`0.012–0.030 Hz`) if crustal heterogeneity causes cycle skipping at shorter periods.

## 5. Azimuth × Distance Uniform Station Thinning

- **Near-Field CAP**: Partition qualified local stations into **`12 × 30°` azimuth sectors × 3 distance rings** (e.g., `20–110 / 110–210 / 210–360 km`) and pick the single highest-SNR station per cell. This eliminates dense-array azimuthal bias and keeps near/tel station counts comparable (`~25–35` stations, max azimuth gap `<= 45°`).
- **Near-Field JointFFI**: Select `10–18` "golden" stations providing 360° coverage with high CAP waveform correlation (`CC >= 0.80`) and small time shift (`|dt| <= 1.5 s`).

## Gate 1 — Verification Checklist
- [ ] All 6 synchronized velocity files generated and `fk` interface depths documented.
- [ ] Clipped, dead, and amplitude-outlier stations logged and excluded.
- [ ] 15-band SNR audit table confirms microseism band and clean P / SH (`<= 0.09 Hz`) / near-field passbands.
- [ ] CAP near-field subset passes uniform thinning (`<= 8` char station names, balanced azimuths).
