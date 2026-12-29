# Synchronized 1D Velocity Model File Formats

All formats are generated from one canonical source layer list `[thick_km, vp, vs, rho, qp, qs]` (with half-space `thick_km = 0`) and receiver crust list (default IASP91: `20 km: 5.80/3.36/2.72`, `15 km: 6.50/3.75/2.92`, half-space: `8.04/4.47/3.32`), plus attenuation `t*_P = 1.00 s`, `t*_S = 4.00 s`.

## 1. `fk` format (`fk_<name>`) — used by `gCAPjoint` near-field & Rayleigh FK
Columns: `thick(km)  vs  vp  rho  qs  qp` (half-space `thick = 0.00`).
```text
   1.00  2.250  4.000  2.350   125.0   250.0
  14.00  3.480  6.000  2.740   250.0   500.0
   0.00  4.470  8.040  3.320   500.0  1000.0
```

## 2. `V_model` format (`V_model_<name>`) — used by `JointFFI` `fk3.2`
Same column order (`thick  vs  vp  rho  qs  qp`), except half-space thickness is **`100.0000`**.

## 3. `tel4` format (`tel4_<name>`) — used by `gCAPjoint1.0` teleseismic `tel4`
Header `#<name>`, followed by `t*_P t*_S n_src vp vs rho thick` (half-space `0.00`), then two identical receiver blocks (`n_rcv vp vs rho thick`, half-space `0.00`) for P and SH.

## 4. `fort.2` format (`fort.2_<name>`) — used by `JointFFI` `green3`
Header `model <name>`, identical layout to `tel4` EXCEPT source half-space thickness is **`100.00`** and receiver half-space thickness is **`999.00`**.

## 5. `SKHASH` (`skhash_vp_<name>.txt`) & `NonLinLoc` (`nlloc_layers_<name>.txt`)
- `SKHASH`: two columns `depth_km  vp_km_s` (strictly monotonic non-decreasing; insert `z_bottom - 0.01` step for piecewise-constant layers).
- `NonLinLoc`: `LAYER  z_top  vp  0.00  vs  0.00  rho  0.00`.
