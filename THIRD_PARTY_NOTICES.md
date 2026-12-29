# Third-Party Notices & Attributions

This plugin bundles a small set of indispensable third-party scientific binaries, lookup tables, and adapted bug-fix scripts so Linux x86_64 workflows run reliably. All third-party components retain their original copyrights and licenses:

1. **NonLinLoc (`skills/hypocenter-firstmotion/bin/{NLLoc,Vel2Grid,Grid2Time}`)**
   - Upstream: Anthony Lomax, *NonLinLoc* probabilistic earthquake location software (`https://github.com/alomax/NonLinLoc`).
   - License: GNU General Public License v3.0 (GPL-3.0).

2. **`gCAPjoint1.0` Adapted Plotting Scripts (`skills/gcapjoint-point-source/scripts/{gcap_plt_local.pl,mecherr_vr.sh}`)**
   - Derived from `gcap_plt.pl` / `mecherr` in `gCAPjoint1.0` (Lupei Zhu & collaborators), modified locally to fix GMT 6 `pssac` explicit-XY shift behavior and dimensionless `VR (%)` depth plotting.

3. **`JointFFI` Adapted MATLAB Library & JB Tables (`skills/joint-ffi-inversion/resources/{ffi_lib/*.m,jb_ref/jb.*}`)**
   - Adapted override functions for `JointFFI` (`gen_Green_sub_varseg_tel.m`, `gen_inv_mat_tel_varseg_nontdly.m`, `gen_inv_mat_cat_wtL_mseg.m`, `gen_inv_mat_cat_tmsmooth_mseg.m`, `gen_Green_sub_mseg_Okada.m`) fixing buried-fault boundary damping, scale-invariant Laplacian normalization, causal pre-padded filtering, row-cached `green3`, and `Tel_shift` onset alignment, plus Jeffreys–Bullen reference travel-time tables (`jb.ptime`, `jb.stime`, `jb.table`).
   - Static subfault Okada calculations invoke `okada85.m` from `IPGP/deformation-lib` when present on the MATLAB path.
