# SAR Sign Conventions, Sensor Parameters & Unwrapping Reference

## 1. Sensor Quick Table

| Sensor | Band | Wavelength $\lambda$ | 1 Fringe ($\lambda/2$) | Typical Look | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Sentinel-1A/C/D | C | `55.46 mm` | `27.73 mm` | Right-looking IW | 12-day repeat; `>3` fringes in 2-3 km core risks C-band unwrap drop |
| NISAR (Freq A) | L | `243.93 mm` | `121.97 mm` | Left-looking (`2005 DHDH` / `HH`) | `~0.8` fringes per 10 cm; high coherence over vegetated/loess terrain |
| LuTan-1 (LT-1) | L | `236.0 mm` | `118.0 mm` | Right-looking stripmap | Steep/moderate inc (`~22°–36°`); fast post-event revisit |

## 2. Unified LOS Sign Convention (Ground-to-Satellite Positive)

In GMTSAR, GAMMA (`gww` export), GBIS, and `JointFFI`:
$$\text{LOS} = l_E u_E + l_N u_N + l_U u_U$$
where **positive LOS = ground moving toward satellite** (uplift $u_U > 0$ produces positive LOS).
- **Right-looking Ascending** (heading $\alpha \approx -12^\circ$): $l_E < 0,\ l_N < 0,\ l_U > 0$ (sensitive to West + Up).
- **Right-looking Descending** (heading $\alpha \approx -168^\circ$): $l_E > 0,\ l_N < 0,\ l_U > 0$ (sensitive to East + Up).
- **Left-looking** (NISAR): East component flips sign relative to right-looking at same heading. ALWAYS compute pixel-wise `(l_E, l_N, l_U)` from `SAT_look` (GMTSAR) or `look_vector` (GAMMA) rather than assuming nominal angles.

## 3. Mandatory Unwrapping & Diagnosis Lessons

1. **GMTSAR Sentinel-1 TOPS**: `shift_topo = 0` ALWAYS; `8×2 / 200 m / 0.10` beats `4×1 / 150 m / 0.06` in low-coherence cores.
2. **GAMMA NISAR**: Never mask using `adf_cc`; run 30-run `adf1/2/3 × cc_ad(0.15..0.35) × mcf(mode 0/1)`. Delaunay `mode 1` cleanly bridges masked holes.
3. **Wrapped-Phase Residual Test**: Compute $R = \left|\frac{1}{N}\sum e^{i(\phi_{\text{obs}} - \phi_{\text{mod}})}\right|$ directly on wrapped phase to test model amplitude/shift independent of unwrapping errors.
4. **C-Band vs L-Band Peak Gap**: Smaller C-band peak than L-band can arise from (a) epicentral C-band unwrap/filter attenuation + (b) post-seismic inelastic loess compaction between day-0 and day-6 acquisitions.
