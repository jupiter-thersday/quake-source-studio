# Prior-Driven LLM Adaptive Scaling Guide (Magnitude, Depth & Tectonic Regime)

**Core Design Principle**: NEVER apply fixed $M_w\ 5.5$ fault dimensions, passbands, time windows, or module lists to a new earthquake. Always gather prior intelligence first (from user input, web search, USGS ComCat / GCMT / CENC / EMSC bulletins, and regional tectonic literature), then let the LLM reason over the physical scales below and present a tailored plan at **Gate 0**.

---

## 1. Magnitude-Regime Strategy Matrix

| Regime | Typical Rupture Scale (Wells & Coppersmith 1994 / Thingbaijam 2017) | Active Modules (LLM Decision) | Point-Source Strategy | Finite-Fault Grid, `catbdry` & Time Windows | Seismic Passbands & Geodesy Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **$M_w < 4.5$**<br>(Micro / Small) | $L \approx 0.5\text{–}2\text{ km}$, $T_{\text{dur}} < 0.5\text{ s}$ | **Run**: Relocation, SKHASH, Near-field CAP, Pre-P 1 s, Shallow Rayleigh<br>**Skip**: Teleseismic CAP/FFI, InSAR (unless ultra-shallow `<1.5 km` or volcanic) | Pure near-field CAP (`0.05–0.20 Hz`) + SKHASH | Typically point-source only (skip FFI unless ultra-dense near-source array `<20 km`) | Teleseismic SNR too weak; near-field high-frequency `0.05–0.25 Hz` |
| **$M_w\ 4.5\text{–}5.5$**<br>(Small–Moderate) | $L \approx 2\text{–}8\text{ km}$, $W \approx 2\text{–}6\text{ km}$, $T_{\text{dur}} \approx 0.5\text{–}2\text{ s}$ | **Run**: Relocation, SKHASH, Near+Tel CAP, Dense FFI; **InSAR only if shallow ($z \lesssim 6\text{–}8\text{ km}$, onshore)**; optional Pre-P & Rayleigh | Near (`0.03–0.10 Hz`) + Tel (`P 0.02–0.10 / 0.15–0.65 Hz`, `SH 0.03–0.09 Hz`) | Dense `12×12` to `16×16` sub-km grid (`~0.4–0.6 km`); usually **buried (`catbdry = 9`)**; `dt = 0.1–0.2 s`, `Tel_shift ≈ 0.20–0.35 s`, `T_P ≈ 20 s`, `T_SH ≈ 52 s` | Watch `0.12–0.22 Hz` ocean microseism; L-band (NISAR/LT-1) strongly preferred over C-band for small shallow deformation |
| **$M_w\ 5.5\text{–}6.5$**<br>(Moderate–Strong) | $L \approx 8\text{–}30\text{ km}$, $W \approx 6\text{–}18\text{ km}$, $T_{\text{dur}} \approx 2\text{–}10\text{ s}$ | **Run Full Multi-Source Suite**: Relocation, SKHASH, Near+Tel CAP, Multi-source Joint FFI, Sentinel-1/NISAR/LT-1 InSAR, optional Pre-P & Rayleigh (up to ~$M_w\ 6.2$) | Near (`0.02–0.08 Hz`) + Tel (`P 0.015–0.10 Hz`, `SH 0.02–0.09 Hz`) | `16×12` to `24×16` (`~1–2 km` subfaults); **`catbdry = 9`** if blind or **`catbdry = 1`** if field/InSAR shows surface break; `T_P ≈ 25–45 s`, `T_SH ≈ 52–75 s`, `Tel_shift ≈ 0.3–0.6 s` | Classic multi-source sweet spot; check near-field broadband clipping (`<50 km`), add strong-motion accelerometers if available |
| **$M_w\ 6.5\text{–}7.5$**<br>(Major) | $L \approx 30\text{–}120\text{ km}$, $W \approx 15\text{–}30\text{ km}$, $T_{\text{dur}} \approx 10\text{–}45\text{ s}$ | **Run**: Relocation, SKHASH (nucleation), Long-period CAP/W-phase, Multi-Segment Joint FFI (Tel + SM + InSAR + GNSS), **skip** Rayleigh unless distant clean paths | Long-period CAP (`0.01–0.05 Hz`) + USGS W-phase / GCMT; expect **nucleation vs. centroid divergence** (`10–50 km`!) | Multi-segment fault guided by InSAR discontinuity + aftershocks (`3–6 km` subfaults); typically **surface-rupturing (`catbdry = 1`)** for shallow crustal; `T_P ≈ 60–100 s`, `T_SH ≈ 90–140 s`, `dt = 0.5–1.0 s` | **Near-field broadband WILL clip** → rely on strong-motion (accel→vel) & GNSS; C-band InSAR decorrelates along fault trace → add **Pixel Offset Tracking (POT)** + L-band SAR; widen AOI to `>= 2× L` |
| **$M_w \ge 7.5$**<br>(Great / Megathrust) | $L \approx 120\text{–}600+\text{ km}$, $W \approx 30\text{–}180\text{ km}$, $T_{\text{dur}} \approx 45\text{–}180+\text{ s}$ | **Run**: W-phase / GCMT, Multi-segment / Curved-slab Joint FFI (Tel + SM + GNSS + InSAR/tsunami), Back-projection for rupture kinematics; **skip** Pre-P 1 s & shallow Rayleigh | **W-phase (`0.002–0.01 Hz`)** replaces standard CAP (point-source assumption breaks at shorter periods) | Curved slab or multi-fault geometry (`10–25 km` subfaults); `T_P/SH = 120–300 s`, `Tel P 0.005–0.15 Hz`, `Tel SH 0.005–0.04 Hz`; consider finite-fault `vr` variation (`1.5–4.5 km/s`) | Mandatory GNSS + InSAR (if onshore/coastal) or seafloor/tsunami constraints; teleseismic SH `<= 0.05 Hz` |

---

## 2. Depth, Onshore/Offshore & Faulting-Style Adjustments

1. **InSAR Detectability Rule-of-Thumb** (before scheduling SAR processing):
   - Peak surface elastic displacement scales roughly as $u_{\max} \propto M_0 / (\mu z_c^2)$:
     - $M_w\ 5.0$: detectable only if $z_c \lesssim 4\text{–}5\text{ km}$;
     - $M_w\ 5.5$: detectable if $z_c \lesssim 10\text{–}12\text{ km}$;
     - $M_w\ 6.0$: detectable if $z_c \lesssim 20\text{–}25\text{ km}$;
     - $M_w \ge 6.5$: generally detectable throughout continental crust (if onshore/near-coast).
   - **Intermediate/Deep Slab Earthquakes ($z > 50\text{–}70\text{ km}$)** or **Far-Offshore Events ($>50\text{ km}$ from coast)**: Skip InSAR and shallow Rayleigh inversion; widen `pP–P` and `sP–P` separation windows in teleseismic modeling.
2. **Faulting Style & Quiver / Geodesy Implications**:
   - **Dip-slip (Thrust `rake ∈ (30°, 150°)` / Normal `rake ∈ (-150°, -30°)`)**: Strong vertical surface deformation (ideal for single-track LOS, though E–W tradeoff remains); quiver vertical component `+V` on screen MUST point **UP** for thrust and **DOWN** for normal.
   - **Strike-slip (`rake ≈ 0°` left-lateral or `±180°` right-lateral)**: Dominantly horizontal motion — **ascending + descending tracks (or GNSS)** are essential; single track has severe ambiguity for N–S striking faults (because polar-orbit SAR is nearly blind to N–S motion, $|l_N| \approx 0.10\text{–}0.13$!). Quiver horizontal arrow MUST match signed strike-slip component (`+U` = along strike for left-lateral `rake ≈ 0°`, `-U` = opposite strike for right-lateral `rake ≈ ±180°`).
3. **Surface Rupture vs. Buried Fault (`catbdry`)**:
   - Check field reports, optical/SAR coherence breaks, and prior centroid depth vs. half-width ($z_c - 0.5 W \sin\delta$): if top edge stays underground, enforce **`catbdry = 9`**; if rupture breaches the free surface, switch top edge to free (**`catbdry = 1`**).
