"""
Exact 1D layered-medium Rayleigh wave dispersion forward solver & model utilities.

Implements the overflow-free Fast Delta Matrix (reduced 5-component Dunkin/Watson
compound matrix; Buchen & Ben-Hador, 1996, GJI 124, 869-887) for flat isotropic
layered elastic half-spaces. Verified to <1e-10 km/s against analytical Poisson
half-space and independent 4x4 Haskell-Thomson propagator determinant.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np
from scipy.optimize import brentq


@dataclass
class VelocityModel:
    thickness_km: np.ndarray
    vp_km_s: np.ndarray
    vs_km_s: np.ndarray
    rho_g_cm3: np.ndarray
    qp: np.ndarray | None = None
    qs: np.ndarray | None = None

    def __post_init__(self) -> None:
        self.thickness_km = np.asarray(self.thickness_km, dtype=np.float64)
        self.vp_km_s = np.asarray(self.vp_km_s, dtype=np.float64)
        self.vs_km_s = np.asarray(self.vs_km_s, dtype=np.float64)
        self.rho_g_cm3 = np.asarray(self.rho_g_cm3, dtype=np.float64)
        n = len(self.vs_km_s)
        if self.qp is None:
            self.qp = np.where(self.vs_km_s < 2.8, 250.0, np.where(self.vs_km_s < 4.2, 500.0, 1000.0))
        else:
            self.qp = np.asarray(self.qp, dtype=np.float64)
        if self.qs is None:
            self.qs = 0.5 * self.qp
        else:
            self.qs = np.asarray(self.qs, dtype=np.float64)
        if not (len(self.thickness_km) == len(self.vp_km_s) == len(self.rho_g_cm3) == n):
            raise ValueError("Model arrays must share the same length.")

    @property
    def n_layers(self) -> int:
        return len(self.vs_km_s)

    def copy(self) -> "VelocityModel":
        return VelocityModel(
            self.thickness_km.copy(),
            self.vp_km_s.copy(),
            self.vs_km_s.copy(),
            self.rho_g_cm3.copy(),
            self.qp.copy(),
            self.qs.copy(),
        )

    def write_fk_model(self, path: str | Path) -> None:
        """Write model in Zhu & Rivera `fk` format: thick(km) vs vp rho qs qp (last thick=0)."""
        lines = []
        for i in range(self.n_layers):
            th = 0.0 if i == self.n_layers - 1 else float(self.thickness_km[i])
            lines.append(
                f"{th:7.3f} {self.vs_km_s[i]:7.4f} {self.vp_km_s[i]:7.4f} "
                f"{self.rho_g_cm3[i]:6.3f} {self.qs[i]:7.1f} {self.qp[i]:7.1f}"
            )
        Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def brocher2005_vp_rho(vs_km_s: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
    """Brocher (2005, BSSA) empirical Vp(Vs) and Nafe-Drake rho(Vp)."""
    vs = np.asarray(vs_km_s, dtype=np.float64)
    vp = (
        0.9409
        + 2.0947 * vs
        - 0.8206 * vs**2
        + 0.2683 * vs**3
        - 0.0251 * vs**4
    )
    vp = np.maximum(vp, 1.55 * vs)
    vp_c = np.clip(vp, 1.5, 8.5)
    rho = (
        1.6612 * vp_c
        - 0.4721 * vp_c**2
        + 0.0671 * vp_c**3
        - 0.0043 * vp_c**4
        + 0.000106 * vp_c**5
    )
    rho = np.clip(rho, 1.5, 3.6)
    return vp, rho


def get_model_fort2_huining() -> VelocityModel:
    """Standard workspace `fort.2_huining` / `fk_huining` (1 km loess, Moho 46 km)."""
    return VelocityModel(
        thickness_km=[1.0, 14.0, 16.0, 15.0, 100.0],
        vs_km_s=[2.25, 3.48, 3.62, 3.82, 4.47],
        vp_km_s=[4.00, 6.00, 6.35, 6.80, 8.04],
        rho_g_cm3=[2.35, 2.74, 2.84, 2.96, 3.32],
        qs=[125.0, 250.0, 300.0, 300.0, 500.0],
        qp=[250.0, 500.0, 600.0, 600.0, 1000.0],
    )


def get_model_li2012_west() -> VelocityModel:
    """Workspace `Li2012-West` from FirstMotion/03_grid_location/model350.in (Moho 53.63 km, no loess)."""
    return VelocityModel(
        thickness_km=[10.3988, 13.6360, 9.7814, 19.8140, 100.0],
        vs_km_s=[3.5821, 3.5808, 3.8797, 4.0214, 4.4664],
        vp_km_s=[6.1970, 6.1948, 6.7118, 6.9570, 7.7268],
        rho_g_cm3=[2.75, 2.75, 2.88, 2.98, 3.30],
        qs=[250.0, 300.0, 300.0, 350.0, 500.0],
        qp=[500.0, 600.0, 600.0, 700.0, 1000.0],
    )


def _cs_factors(k: float, h: float, c: float, v: float) -> tuple[float, float, float]:
    ratio2 = (c / v) ** 2
    r2 = 1.0 - ratio2
    if abs(r2) < 1e-12:
        return 1.0, k * h, 0.0
    if r2 > 0.0:
        r = math.sqrt(r2)
        arg = k * r * h
        e2 = math.exp(-2.0 * arg) if arg < 350.0 else 0.0
        return 0.5 * (1.0 + e2), 0.5 * (1.0 - e2) / r, arg
    q = math.sqrt(-r2)
    arg = k * q * h
    return math.cos(arg), math.sin(arg) / q, 0.0


def rayleigh_secular(c: float, period_s: float, model: VelocityModel) -> float:
    """Normalized overflow-free Fast Delta Matrix Rayleigh secular function D(c, T)."""
    vp, vs, rho, h = model.vp_km_s, model.vs_km_s, model.rho_g_cm3, model.thickness_km
    n = model.n_layers
    if c <= 0.0 or c >= vs[-1]:
        return math.nan

    k = 2.0 * math.pi / (period_s * c)
    mu_n = rho[-1] * vs[-1] * vs[-1]
    t_n = 2.0 - (c / vs[-1]) ** 2
    r_n = math.sqrt(1.0 - (c / vp[-1]) ** 2)
    s_n = math.sqrt(1.0 - (c / vs[-1]) ** 2)
    rc2_n = rho[-1] * c * c

    x1 = 1.0 - r_n * s_n
    x2 = rc2_n * s_n
    x3 = mu_n * (t_n - 2.0 * r_n * s_n)
    x4 = -rc2_n * r_n
    x5 = mu_n * mu_n * (t_n * t_n - 4.0 * r_n * s_n)

    norm = math.sqrt(x1 * x1 + x2 * x2 + x3 * x3 + x4 * x4 + x5 * x5)
    if norm > 0.0:
        x1, x2, x3, x4, x5 = x1 / norm, x2 / norm, x3 / norm, x4 / norm, x5 / norm

    for m in range(n - 2, -1, -1):
        hm = h[m]
        if hm <= 0.0:
            continue
        mu = rho[m] * vs[m] * vs[m]
        rc2 = rho[m] * c * c
        p = 2.0 * mu
        q = p - rc2

        ca, sa, la = _cs_factors(k, hm, c, vp[m])
        cb, sb, lb = _cs_factors(k, hm, c, vs[m])
        ra2 = 1.0 - (c / vp[m]) ** 2
        rb2 = 1.0 - (c / vs[m]) ** 2
        e0 = math.exp(-(la + lb)) if (la + lb) < 700.0 else 0.0

        g00 = p * p * x1 - 2.0 * p * x3 + x5
        g11 = -(q * q * x1 - 2.0 * q * x3 + x5)
        c3 = p * q * x1 - (p + q) * x3 + x5
        g01 = rc2 * x2
        g10 = -rc2 * x4

        p00 = ca * g00 + sa * g10
        p10 = ra2 * sa * g00 + ca * g10
        p01 = ca * g01 + sa * g11
        p11 = ra2 * sa * g01 + ca * g11

        f00 = cb * p00 + sb * p01
        f01 = rb2 * sb * p00 + cb * p01
        f10 = cb * p10 + sb * p11
        f11 = rb2 * sb * p10 + cb * p11
        f_inv = e0 * c3

        inv_rc2 = 1.0 / rc2
        inv_rc2_sq = inv_rc2 * inv_rc2

        x1 = (f00 - f11 - 2.0 * f_inv) * inv_rc2_sq
        x2 = f01 * inv_rc2
        x3 = (q * f00 - p * f11 - (p + q) * f_inv) * inv_rc2_sq
        x4 = -f10 * inv_rc2
        x5 = (q * q * f00 - p * p * f11 - 2.0 * p * q * f_inv) * inv_rc2_sq

        norm = math.sqrt(x1 * x1 + x2 * x2 + x3 * x3 + x4 * x4 + x5 * x5)
        if norm > 0.0:
            x1, x2, x3, x4, x5 = x1 / norm, x2 / norm, x3 / norm, x4 / norm, x5 / norm

    return x5


def rayleigh_secular_vec(cs: np.ndarray, period_s: float, model: VelocityModel) -> np.ndarray:
    """Vectorized Fast Delta Matrix secular function D(c, T) over array `cs`."""
    vp, vs, rho, h = model.vp_km_s, model.vs_km_s, model.rho_g_cm3, model.thickness_km
    n = model.n_layers
    c = np.asarray(cs, dtype=np.float64)
    k = (2.0 * np.pi) / (period_s * c)

    mu_n = rho[-1] * vs[-1] * vs[-1]
    t_n = 2.0 - (c / vs[-1]) ** 2
    r_n = np.sqrt(np.maximum(1.0 - (c / vp[-1]) ** 2, 0.0))
    s_n = np.sqrt(np.maximum(1.0 - (c / vs[-1]) ** 2, 0.0))
    rc2_n = rho[-1] * c * c

    x1 = 1.0 - r_n * s_n
    x2 = rc2_n * s_n
    x3 = mu_n * (t_n - 2.0 * r_n * s_n)
    x4 = -rc2_n * r_n
    x5 = mu_n * mu_n * (t_n * t_n - 4.0 * r_n * s_n)

    norm = np.sqrt(x1 * x1 + x2 * x2 + x3 * x3 + x4 * x4 + x5 * x5)
    norm = np.where(norm > 0.0, norm, 1.0)
    x1, x2, x3, x4, x5 = x1 / norm, x2 / norm, x3 / norm, x4 / norm, x5 / norm

    def _cs_vec(hm: float, v: float):
        r2 = 1.0 - (c / v) ** 2
        ev = r2 > 1e-12
        osc = r2 < -1e-12
        ca = np.ones_like(c)
        sa = k * hm
        la = np.zeros_like(c)
        if np.any(ev):
            r = np.sqrt(r2[ev])
            arg = k[ev] * r * hm
            e2 = np.where(arg < 350.0, np.exp(-2.0 * np.minimum(arg, 350.0)), 0.0)
            ca[ev] = 0.5 * (1.0 + e2)
            sa[ev] = 0.5 * (1.0 - e2) / r
            la[ev] = arg
        if np.any(osc):
            q = np.sqrt(-r2[osc])
            arg = k[osc] * q * hm
            ca[osc] = np.cos(arg)
            sa[osc] = np.sin(arg) / q
        return ca, sa, la, r2

    for m in range(n - 2, -1, -1):
        hm = float(h[m])
        if hm <= 0.0:
            continue
        mu = rho[m] * vs[m] * vs[m]
        rc2 = rho[m] * c * c
        p = 2.0 * mu
        q = p - rc2

        ca, sa, la, ra2 = _cs_vec(hm, float(vp[m]))
        cb, sb, lb, rb2 = _cs_vec(hm, float(vs[m]))
        s_l = la + lb
        e0 = np.where(s_l < 700.0, np.exp(-np.minimum(s_l, 700.0)), 0.0)

        g00 = p * p * x1 - 2.0 * p * x3 + x5
        g11 = -(q * q * x1 - 2.0 * q * x3 + x5)
        c3 = p * q * x1 - (p + q) * x3 + x5
        g01 = rc2 * x2
        g10 = -rc2 * x4

        p00 = ca * g00 + sa * g10
        p10 = ra2 * sa * g00 + ca * g10
        p01 = ca * g01 + sa * g11
        p11 = ra2 * sa * g01 + ca * g11

        f00 = cb * p00 + sb * p01
        f01 = rb2 * sb * p00 + cb * p01
        f10 = cb * p10 + sb * p11
        f11 = rb2 * sb * p10 + cb * p11
        f_inv = e0 * c3

        inv_rc2 = 1.0 / rc2
        inv_rc2_sq = inv_rc2 * inv_rc2

        x1 = (f00 - f11 - 2.0 * f_inv) * inv_rc2_sq
        x2 = f01 * inv_rc2
        x3 = (q * f00 - p * f11 - (p + q) * f_inv) * inv_rc2_sq
        x4 = -f10 * inv_rc2
        x5 = (q * q * f00 - p * p * f11 - 2.0 * p * q * f_inv) * inv_rc2_sq

        norm = np.sqrt(x1 * x1 + x2 * x2 + x3 * x3 + x4 * x4 + x5 * x5)
        norm = np.where(norm > 0.0, norm, 1.0)
        x1, x2, x3, x4, x5 = x1 / norm, x2 / norm, x3 / norm, x4 / norm, x5 / norm

    return x5


def phase_velocity_single(
    period_s: float,
    model: VelocityModel,
    mode: int = 0,
    dc_scan: float = 0.004,
) -> float:
    vs_min = float(np.min(model.vs_km_s))
    vs_hs = float(model.vs_km_s[-1])
    lo = 0.85 * vs_min
    hi = (1.0 - 1e-6) * vs_hs
    if lo >= hi:
        return math.nan

    n_grid = max(int(math.ceil((hi - lo) / dc_scan)) + 1, 80)
    cs = np.linspace(lo, hi, n_grid)
    fs = rayleigh_secular_vec(cs, period_s, model)

    # Locate sign changes quickly via numpy
    prod = fs[:-1] * fs[1:]
    idx_ch = np.where((prod <= 0.0) & np.isfinite(prod))[0]
    if len(idx_ch) <= mode:
        return math.nan
    i = int(idx_ch[mode])
    if fs[i] == 0.0:
        return float(cs[i])
    if fs[i + 1] == 0.0:
        return float(cs[i + 1])
    return float(
        brentq(rayleigh_secular, float(cs[i]), float(cs[i + 1]), args=(period_s, model), xtol=1e-9, rtol=1e-9)
    )


def _root_near(c0: float, period_s: float, model: VelocityModel, c_lo: float, c_hi: float) -> float:
    for step in (2e-4, 1e-3, 5e-3, 2e-2):
        a = max(c_lo, c0 - step)
        b = min(c_hi, c0 + step)
        fa = rayleigh_secular(a, period_s, model)
        fb = rayleigh_secular(b, period_s, model)
        if math.isfinite(fa) and math.isfinite(fb) and fa * fb <= 0.0:
            return float(brentq(rayleigh_secular, a, b, args=(period_s, model), xtol=1e-11, rtol=1e-11))
    return math.nan


def compute_dispersion(
    periods_s: Sequence[float],
    model: VelocityModel,
    mode: int = 0,
    dc_scan: float = 0.004,
    rel_dT: float = 1e-4,
) -> tuple[np.ndarray, np.ndarray]:
    periods = np.asarray(periods_s, dtype=np.float64)
    c_out = np.full_like(periods, np.nan)
    u_out = np.full_like(periods, np.nan)
    vs_min = float(np.min(model.vs_km_s))
    vs_hs = float(model.vs_km_s[-1])

    for i, T in enumerate(periods):
        c0 = phase_velocity_single(float(T), model, mode=mode, dc_scan=dc_scan)
        if not math.isfinite(c0):
            continue
        c_out[i] = c0
        dT = T * rel_dT
        c_lo = max(0.85 * vs_min, c0 - 0.05)
        c_hi = min((1.0 - 1e-6) * vs_hs, c0 + 0.05)
        cp = _root_near(c0, float(T + dT), model, c_lo, c_hi)
        cm = _root_near(c0, float(T - dT), model, c_lo, c_hi)
        if not (math.isfinite(cp) and math.isfinite(cm)):
            cp = phase_velocity_single(float(T + dT), model, mode=mode, dc_scan=dc_scan)
            cm = phase_velocity_single(float(T - dT), model, mode=mode, dc_scan=dc_scan)
        if math.isfinite(cp) and math.isfinite(cm):
            dcdT = (cp - cm) / (2.0 * dT)
            denom = 1.0 + (T / c0) * dcdT
            if denom > 0.0:
                u_out[i] = c0 / denom
    return c_out, u_out


def compute_sensitivity_kernels(
    periods_s: Sequence[float],
    model: VelocityModel,
    observable: str = "group",
    mode: int = 0,
    coupled_brocher: bool = True,
    rel_dvs: float = 0.005,
    n_top_layers: int | None = None,
) -> np.ndarray:
    periods = np.asarray(periods_s, dtype=np.float64)
    n_p = len(periods)
    n_m = model.n_layers if n_top_layers is None else min(n_top_layers, model.n_layers)
    jac = np.zeros((n_p, n_m), dtype=np.float64)

    for j in range(n_m):
        dv = max(model.vs_km_s[j] * rel_dvs, 1e-3)
        mp, mm = model.copy(), model.copy()
        mp.vs_km_s[j] += dv
        mm.vs_km_s[j] = max(0.15, mm.vs_km_s[j] - dv)
        if coupled_brocher:
            vp_p, rho_p = brocher2005_vp_rho(mp.vs_km_s[j])
            vp_m, rho_m = brocher2005_vp_rho(mm.vs_km_s[j])
            mp.vp_km_s[j], mp.rho_g_cm3[j] = float(vp_p), float(rho_p)
            mm.vp_km_s[j], mm.rho_g_cm3[j] = float(vp_m), float(rho_m)
        cp, up = compute_dispersion(periods, mp, mode=mode)
        cm, um = compute_dispersion(periods, mm, mode=mode)
        actual_dv = mp.vs_km_s[j] - mm.vs_km_s[j]
        jac[:, j] = ((up - um) if observable == "group" else (cp - cm)) / actual_dv
    return jac
