function [Gmat0, dmat, XW0] = gen_inv_mat_tel_varseg_nontdly(Dinfo, iPar)
% Local enhanced & accelerated version of gen_inv_mat_tel_varseg_nontdly:
%   1. Supports phase-specific bandpass filters: fpar.Tel_bp_P & fpar.Tel_bp_SH.
%   2. Supports phase-specific displacement/velocity: Tel_vel_P & Tel_vel_SH
%      (falls back to Tel_vel if phase-specific flags are absent).
%   3. Supports causal (Tel_zp=0, 4-pole butterworth sosfilt) or zero-phase (Tel_zp=1).
%   4. Supports balanced P-vs-SH & gentle per-trace normalization (Tel_sh_wt, Tel_trace_norm),
%      and optional P-only / SH-only inversion via Tel_sh_wt = 0 or Tel_p_wt = 0.
%   5. Caches identical-depth GF reading/filtering across strike columns on dense grids (~16x faster).

disp('Gmat for Tel Varseg (local ffi_lib dense-HF)');
model = gen_model('fort.2');
F = ft1();
F = F.read(Dinfo.fname);
if isempty(Dinfo.wt)
    Wt = F.ft12wt();
else
    Wt = Dinfo.wt;
end
intfname = Dinfo.fname;
[ps, par, Spar, fpar] = invPar2par(iPar);

tl = Dinfo.tl;
dt_out = Dinfo.dt;
nl = round(tl / dt_out);
prestart = par.prestart;
tel_pre = fpar.Tel_pre;
stnnum = length(Wt);

% Check optional settings
use_zp = isfield(fpar, 'Tel_zp') && fpar.Tel_zp == 1;
use_vel_def = isfield(fpar, 'Tel_vel') && fpar.Tel_vel == 1;
use_vel_P = use_vel_def;
use_vel_SH = use_vel_def;
if isfield(fpar, 'Tel_vel_P'),  use_vel_P  = (fpar.Tel_vel_P == 1);  end
if isfield(fpar, 'Tel_vel_SH'), use_vel_SH = (fpar.Tel_vel_SH == 1); end

use_trnorm = isfield(fpar, 'Tel_trace_norm') && fpar.Tel_trace_norm == 1;
sh_wt = 1.0;
if isfield(fpar, 'Tel_sh_wt'), sh_wt = fpar.Tel_sh_wt; end
p_wt = 1.0;
if isfield(fpar, 'Tel_p_wt'), p_wt = fpar.Tel_p_wt; end
has_dual_bp = isfield(fpar, 'Tel_bp_P') && isfield(fpar, 'Tel_bp_SH');

temp = dir('i_cut');
if length(temp) == 1
    fid2 = fopen('i_cut', 'r');
    cutm = fscanf(fid2, '%*s %*i %f', [1, stnnum]);
    fclose(fid2);
else
    cutm = 1000 * ones(stnnum, 1);
end
N = find(Wt > 0);
cutm = cutm(N);

F = ft1();
F = F.read(intfname);
nwt = find(Wt > 0);
Wt2 = Wt(nwt);
stnnum2 = length(Wt2);
F = F.sort(nwt);
F.prestart = fpar.Tel_pre + fpar.Tel_shift;
F = F.align;
TaryF = ([1:round(F.tl / F.dt)] - 1) * F.dt;
Tary = ([1:nl] - 1) * dt_out;

IBC_all = F.ft1par.IBC;

% Helper local filter function
    function y = apply_flt(x_row, delta, bp_band, zp_flag, vel_flag)
        y = double(x_row(:)');
        if vel_flag
            y = [0, diff(y) / delta];
        end
        if ~isempty(bp_band)
            wr = 1 / (2 * delta);
            if zp_flag
                zp_ord = 2;
                if isfield(fpar, 'Tel_zp_ord'), zp_ord = fpar.Tel_zp_ord; end
                [zb, pb, kb] = butter(zp_ord, bp_band / wr, 'bandpass');
                [sos, g] = zp2sos(zb, pb, kb);
                y = filtfilt(sos, g, y);
            else
                c_ord = 4;
                if isfield(fpar, 'Tel_ord'), c_ord = fpar.Tel_ord; end
                [zb, pb, kb] = butter(c_ord, bp_band / wr, 'bandpass');
                [sos, g] = zp2sos(zb, pb, kb);
                y = sosfilt(sos, y')' * g;
            end
        end
    end

% Precompute P-window cosine taper mask if requested
p_mask = ones(size(Tary));
has_p_end = isfield(fpar, 'Tel_P_end') && fpar.Tel_P_end > 0 && fpar.Tel_P_end < tl;
if has_p_end
    t_cut = fpar.Tel_P_end;
    tap_w = 2.0;
    idx_t = (Tary >= t_cut - tap_w) & (Tary < t_cut);
    p_mask(idx_t) = 0.5 * (1 + cos(pi * (Tary(idx_t) - (t_cut - tap_w)) / tap_w));
    p_mask(Tary >= t_cut) = 0;
end

% Filter data and compute optional per-trace / P-SH balancing weights
dmat_rows = zeros(F.recnum, nl);
trace_scale = ones(F.recnum, 1);

for i = 1:F.recnum
    data = F.Dmat(i, :);
    dt_f = F.dt;
    cutn = round(cutm(i) / dt_f);
    if cutn >= 1 && cutn <= length(data)
        data(cutn:end) = 0;
    end
    pre_n = max(1, round(F.prestart / dt_f));
    data = data - mean(data(1:pre_n));
    data = data * Wt2(i);

    is_p = (IBC_all(i, 2) == 1);
    if has_dual_bp
        bp_i = fpar.Tel_bp_P;
        if ~is_p, bp_i = fpar.Tel_bp_SH; end
    elseif isfield(fpar, 'Tel_bp')
        bp_i = fpar.Tel_bp;
    else
        bp_i = [];
    end
    vel_i = use_vel_P;
    if ~is_p, vel_i = use_vel_SH; end

    data = apply_flt(data, dt_f, bp_i, use_zp, vel_i);
    data_i = interp1(TaryF, data, Tary, 'linear', 0);
    if is_p && has_p_end
        data_i = data_i .* p_mask;
    end
    dmat_rows(i, :) = data_i;
end

% Apply trace normalization or P/SH balancing if requested
is_p_vec = (IBC_all(:, 2) == 1);
if use_trnorm
    norms = sqrt(sum(dmat_rows.^2, 2));
    for ph = [1, 0]
        idx = find(is_p_vec == ph);
        if isempty(idx), continue; end
        med_n = median(norms(idx));
        if med_n <= 0, continue; end
        for ii = idx'
            denom = max(norms(ii), 0.35 * med_n);
            trace_scale(ii) = med_n / denom;
        end
    end
    e_p = sum(sum((dmat_rows(is_p_vec, :) .* trace_scale(is_p_vec)).^2));
    e_s = sum(sum((dmat_rows(~is_p_vec, :) .* trace_scale(~is_p_vec)).^2));
    if e_p > 0 && e_s > 0
        s_fac = sqrt(e_p / e_s) * sh_wt;
        trace_scale(~is_p_vec) = trace_scale(~is_p_vec) * s_fac;
        trace_scale(is_p_vec)  = trace_scale(is_p_vec)  * p_wt;
    else
        trace_scale(~is_p_vec) = trace_scale(~is_p_vec) * sh_wt;
        trace_scale(is_p_vec)  = trace_scale(is_p_vec)  * p_wt;
    end
else
    trace_scale(~is_p_vec) = sh_wt;
    trace_scale(is_p_vec)  = p_wt;
end

dmat = reshape((dmat_rows .* trace_scale)', [], 1);

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Read and filter Green's functions identically (cached by depth/mechanism)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
GFdir = [Dinfo.Gfname, 'GF_dir'];
[~, ~, Gnl, Ginc] = read_tel_Green([GFdir, '/Tel_green_001_1'], Wt);
pad_s = 20.0;
pad_n = round(pad_s / Ginc);
Gnl_pad = Gnl + pad_n;
use_varmodel = isfield(fpar, 'Tel_varmodel') && fpar.Tel_varmodel == 1;

gf_cache = containers.Map('KeyType', 'char', 'ValueType', 'any');
gf_by_ps = cell(length(ps), Spar(1).Sid);

for seg = 1:length(Spar)
    spar = Spar(seg);
    for j = 1:spar.ny
        for i = 1:spar.nx
            psind = iPar.Sparind2psind(seg, i, j);
            for m = 1:Spar(1).Sid
                ckey = sprintf('%.4f_%.2f_%.2f_%.2f_%.2f_%d', ...
                    ps(psind, 3), ps(psind, 4), ps(psind, 5), ps(psind, 6), ps(psind, 7), m);
                if ~use_varmodel && isKey(gf_cache, ckey)
                    gf_by_ps{psind, m} = gf_cache(ckey);
                else
                    gpath = sprintf('%s/Tel_green_%03d_%d', GFdir, psind, m);
                    [Green_tmp, ~, Gnl, Ginc] = read_tel_Green(gpath, Wt);
                    Gdata_raw = reshape(Green_tmp, [Gnl, stnnum2])';  % [stnnum2 x Gnl]
                    Gdata_pad = [zeros(stnnum2, pad_n), Gdata_raw];
                    for p = 1:stnnum2
                        is_p = (IBC_all(p, 2) == 1);
                        if has_dual_bp
                            bp_i = fpar.Tel_bp_P;
                            if ~is_p, bp_i = fpar.Tel_bp_SH; end
                        elseif isfield(fpar, 'Tel_bp')
                            bp_i = fpar.Tel_bp;
                        else
                            bp_i = [];
                        end
                        vel_i = use_vel_P;
                        if ~is_p, vel_i = use_vel_SH; end
                        Gdata_pad(p, :) = apply_flt(Gdata_pad(p, :), Ginc, bp_i, use_zp, vel_i);
                    end
                    % Pre-scale by Wt2 * trace_scale
                    Gdata_pad = Gdata_pad .* (Wt2(:) .* trace_scale(:));
                    gf_by_ps{psind, m} = Gdata_pad;
                    if ~use_varmodel
                        gf_cache(ckey) = Gdata_pad;
                    end
                end
            end
        end
    end
end

infary = F.ft1par.infary;
IBC = F.ft1par.IBC;
n1 = (IBC(:, 2) == 1);
n2 = (IBC(:, 2) ~= 1);
segnum = length(Spar);
Slat0 = par.Slat;
Slon0 = par.Slon;

Gmat0 = zeros(length(dmat), iPar.xlen);
XW0 = zeros(iPar.xlen, 1);

for seg = 1:segnum
    rade = 6370 * 2 * pi / 360;
    spar = Spar(seg);
    sdep = spar.sdep;
    nx = spar.nx;
    ny = spar.ny;
    sx = spar.sx;
    sy = spar.sy;
    [rv, rv2] = deal(1e10);
    sm = spar.sm;
    tsm = spar.tsm;
    cridist = spar.cridist;
    tini = 0;

    V = zeros(ny, length(n1));
    for j = 1:ny
        pssub = Sparind2psind(Spar, seg, 1, j);
        sdp = ps(pssub, 3);
        ns_idx = find(model(:, 4) < sdp, 1, 'last');
        if isempty(ns_idx), ns_idx = 1; end
        V(j, n1) = model(ns_idx, 1);
        V(j, n2) = model(ns_idx, 2);
    end
    xinc = spar.xinc;
    yinc = spar.yinc;
    TaryG = (([1:Gnl_pad] - 1) - pad_n) * Ginc;
    Taryd = ([1:nl] - 1) * dt_out;

    for i = 1:nx
        for j = 1:ny
            psind = Sparind2psind(Spar, seg, i, j);
            subla = ps(psind, 1);
            sublo = ps(psind, 2);
            subdp = ps(psind, 3);
            [dis_s, azi_s] = distance(Slat0, Slon0, subla, sublo);
            dist = sqrt(((i - sx) * xinc)^2 + ((j - sy) * yinc)^2);

            for m = 1:2
                Gmat_pm = gf_by_ps{psind, m};  % [stnnum2 x Gnl_pad]
                for p = 1:stnnum2
                    azi = infary(p, 1);
                    parp = infary(p, 4);
                    ts = dis_s * rade * cosd(azi - azi_s) * parp + (subdp - sdep) * sqrt(max(1 / V(j, p)^2 - parp^2, 0));
                    Gdata = Gmat_pm(p, :);
                    is_p = (IBC(p, 2) == 1);
                    row_idx = (p - 1) * nl + (1:nl);
                    for k = 1:sm
                        if dist < cridist
                            tdly = dist / rv + (k - 1) * tsm - ts + tini;
                        else
                            tdly = cridist / rv + (dist - cridist) / rv2 + (k - 1) * tsm - ts + tini;
                        end
                        xind = Sparind2xind(Spar, seg, i, j, k, m, Spar(1).Sid);
                        XW0(xind) = 1;
                        data_t = interp1(TaryG + tdly + prestart + tel_pre, Gdata, Taryd, 'linear', 0);
                        if is_p && has_p_end
                            data_t = data_t .* p_mask;
                        end
                        Gmat0(row_idx, xind) = data_t';
                    end
                end
            end
        end
    end
end
Gmat0(isnan(Gmat0)) = 0;
end
