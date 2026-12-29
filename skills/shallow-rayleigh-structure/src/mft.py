"""
Adaptive Multiple-Filter Technique (MFT / FTAN) and Z-R retrograde ellipticity QC
for short-period Rayleigh-wave group-velocity dispersion extraction.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy.signal import hilbert


def adaptive_alpha(dist_km: float, scale: float = 1.0) -> float:
    """Distance-adaptive Gaussian filter parameter alpha (Herrmann / Huang 2026)."""
    if dist_km < 50.0:
        base = 6.25
    elif dist_km < 120.0:
        base = 12.5
    elif dist_km < 200.0:
        base = 25.0
    else:
        base = 50.0
    return base * scale


def gaussian_analytic(data: np.ndarray, dt: float, f0: float, alpha: float) -> np.ndarray:
    """Apply frequency-domain Gaussian filter exp(-alpha*((f-f0)/f0)^2) -> analytic signal."""
    n = len(data)
    nfft = 1 << (n - 1).bit_length()
    spec = np.fft.fft(data, n=nfft)
    freqs = np.fft.fftfreq(nfft, d=dt)
    filt = np.zeros(nfft, dtype=np.float64)
    pos = freqs > 0.0
    filt[pos] = 2.0 * np.exp(-alpha * ((freqs[pos] - f0) / f0) ** 2)
    return np.fft.ifft(spec * filt)[:n]


def zr_retrograde_correlation(
    z_data: np.ndarray,
    r_data: np.ndarray,
    dt: float,
    t_rel: np.ndarray,
    t_win_start: float,
    t_win_end: float,
    fmin: float = 0.2,
    fmax: float = 1.0,
) -> tuple[float, float, np.ndarray, np.ndarray, np.ndarray]:
    """Compute Z vs Hilbert-shifted R correlation in [fmin, fmax] Hz within [t_win_start, t_win_end].

    For a fundamental-mode retrograde Rayleigh wave (Z positive UP, R positive AWAY from source):
      u_z(t) = A_z cos(wt - kx)
      u_r(t) = A_r sin(wt - kx)  (or -sin depending on sign of phase)
    Applying the Hilbert transform H[u_r] shifts phase by -90 deg (imag(analytic(u_r)) = H[u_r]).
    Returns:
      corr_signed: Pearson correlation between Z and +H(R) (positive => retrograde for Z-up, R-away)
      zr_amp_ratio: RMS(Z) / RMS(R) in the Rayleigh window
      t_seg, z_seg, hr_seg: normalized waveform segments for plotting (Fig. 2c style)
    """
    from scipy.signal import butter, sosfiltfilt

    sos = butter(4, [fmin, fmax], btype="bandpass", fs=1.0 / dt, output="sos")
    zf = sosfiltfilt(sos, z_data)
    rf = sosfiltfilt(sos, r_data)
    hr = np.imag(hilbert(rf))

    m = (t_rel >= t_win_start) & (t_rel <= t_win_end)
    if np.sum(m) < 20:
        return np.nan, np.nan, np.array([]), np.array([]), np.array([])

    zs = zf[m] - np.mean(zf[m])
    hrs = hr[m] - np.mean(hr[m])
    rs = rf[m] - np.mean(rf[m])
    nz = float(np.linalg.norm(zs))
    nhr = float(np.linalg.norm(hrs))
    nr = float(np.linalg.norm(rs))
    if nz <= 1e-30 or nhr <= 1e-30:
        return np.nan, np.nan, t_rel[m], zs, hrs
    corr_signed = float(np.dot(zs, hrs) / (nz * nhr))
    zr_ratio = float(nz / max(nr, 1e-30))
    return corr_signed, zr_ratio, t_rel[m], zs / np.max(np.abs(zs)), hrs / np.max(np.abs(hrs))


@dataclass
class MFTResult:
    periods_s: np.ndarray
    vel_grid_km_s: np.ndarray
    amp_map: np.ndarray          # (n_vel, n_periods), column-normalized
    u_raw_km_s: np.ndarray       # raw peak velocity at each period (within search window)
    u_pick_km_s: np.ndarray      # QC-passed group velocity
    snr_per_period: np.ndarray
    zr_corr_per_period: np.ndarray  # signed Z vs H(R) correlation at each period
    valid_mask: np.ndarray
    alpha_used: float


def run_mft(
    z_data: np.ndarray,
    dt: float,
    t_rel: np.ndarray,
    dist_km: float,
    periods_s: Sequence[float],
    r_data: np.ndarray | None = None,
    vmin_km_s: float = 0.8,
    vmax_km_s: float = 4.0,
    n_vel: int = 321,
    alpha: float | None = None,
    alpha_scale: float = 1.0,
    min_wavelengths: float = 2.5,
    min_snr: float = 5.0,
    min_zr_corr: float = 0.45,
    require_retrograde_sign: float | None = None,
    u_guide_km_s: np.ndarray | None = None,
    guide_half_width: float = 0.85,
    max_jump_km_s: float = 0.40,
) -> MFTResult:
    """Extract fundamental-mode Rayleigh group velocity U(T) via MFT."""
    periods = np.asarray(periods_s, dtype=np.float64)
    vel_grid = np.linspace(vmin_km_s, vmax_km_s, n_vel)
    t_grid = dist_km / vel_grid
    alpha_eff = adaptive_alpha(dist_km, scale=alpha_scale) if alpha is None else float(alpha)

    n_p = len(periods)
    amp_map = np.zeros((n_vel, n_p), dtype=np.float64)
    u_raw = np.full(n_p, np.nan)
    u_pick = np.full(n_p, np.nan)
    snr_arr = np.full(n_p, np.nan)
    zr_arr = np.full(n_p, np.nan)
    valid = np.zeros(n_p, dtype=bool)

    noise_mask = (t_rel >= -60.0) & (t_rel <= -5.0)
    has_noise = int(np.sum(noise_mask)) >= 50

    for j, T in enumerate(periods):
        f0 = 1.0 / T
        if f0 >= 0.42 / dt:
            continue
        az = gaussian_analytic(z_data, dt, f0, alpha_eff)
        env_z = np.abs(az)
        env_v = np.interp(t_grid, t_rel, env_z, left=0.0, right=0.0)
        pk_all = float(np.max(env_v))
        if pk_all <= 0.0:
            continue
        amp_map[:, j] = env_v / pk_all

        # Optional gentle guide corridor around physical fundamental-mode velocity
        if u_guide_km_s is not None and np.isfinite(u_guide_km_s[j]):
            lo_g = max(vmin_km_s, u_guide_km_s[j] - guide_half_width)
            hi_g = min(vmax_km_s, u_guide_km_s[j] + guide_half_width)
            gmask = (vel_grid >= lo_g) & (vel_grid <= hi_g)
            sub_env = np.where(gmask, env_v, -1.0)
            idx_pk = int(np.argmax(sub_env))
        else:
            idx_pk = int(np.argmax(env_v))

        # Sub-grid parabolic interpolation
        if 0 < idx_pk < n_vel - 1:
            y0, y1, y2 = env_v[idx_pk - 1], env_v[idx_pk], env_v[idx_pk + 1]
            den = y0 - 2.0 * y1 + y2
            sh = float(np.clip(0.5 * (y0 - y2) / den, -0.5, 0.5)) if abs(den) > 1e-30 else 0.0
            u_est = vel_grid[idx_pk] + sh * (vel_grid[1] - vel_grid[0])
        else:
            u_est = float(vel_grid[idx_pk])
        u_raw[j] = u_est

        # Narrowband SNR
        if has_noise:
            n_rms = float(np.sqrt(np.mean(env_z[noise_mask] ** 2)))
        else:
            n_rms = float(np.percentile(env_z, 15))
        snr = float(env_v[idx_pk]) / max(n_rms, 1e-30)
        snr_arr[j] = snr

        # Far-field wavelength criterion: dist >= min_wavelengths * lambda (approx U*T)
        if dist_km < min_wavelengths * u_est * T:
            continue
        if snr < min_snr:
            continue

        # Period-specific Z vs H(R) polarization check
        zr_ok = True
        if r_data is not None:
            ar = gaussian_analytic(r_data, dt, f0, alpha_eff)
            t_pk = dist_km / u_est
            win = (t_rel >= t_pk - 1.5 * T) & (t_rel <= t_pk + 1.5 * T)
            if int(np.sum(win)) >= 12:
                zs = np.real(az[win])
                hrs = np.imag(ar[win])
                den = float(np.linalg.norm(zs) * np.linalg.norm(hrs))
                corr = float(np.dot(zs, hrs) / den) if den > 1e-30 else 0.0
                zr_arr[j] = corr
                if require_retrograde_sign is not None:
                    if corr * require_retrograde_sign < min_zr_corr:
                        zr_ok = False
                elif abs(corr) < min_zr_corr:
                    zr_ok = False

        if zr_ok:
            u_pick[j] = u_est
            valid[j] = True

    # Enforce smooth single-branch continuity
    idx = np.where(valid)[0]
    if len(idx) >= 3:
        branches: list[list[int]] = []
        cur = [int(idx[0])]
        for k in idx[1:]:
            k = int(k)
            if abs(u_pick[k] - u_pick[cur[-1]]) <= max_jump_km_s:
                cur.append(k)
            else:
                branches.append(cur)
                cur = [k]
        branches.append(cur)
        best = max(branches, key=len)
        new_valid = np.zeros_like(valid, dtype=bool)
        new_valid[best] = True
        u_pick = np.where(new_valid, u_pick, np.nan)
        valid = new_valid

    return MFTResult(
        periods_s=periods,
        vel_grid_km_s=vel_grid,
        amp_map=amp_map,
        u_raw_km_s=u_raw,
        u_pick_km_s=u_pick,
        snr_per_period=snr_arr,
        zr_corr_per_period=zr_arr,
        valid_mask=valid,
        alpha_used=alpha_eff,
    )
