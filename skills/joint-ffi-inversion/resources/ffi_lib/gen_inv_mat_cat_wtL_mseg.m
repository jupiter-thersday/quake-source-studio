function Gmat2 = gen_inv_mat_cat_wtL_mseg(Gmat, ~, invPar)
% Scale-invariant & accelerated local version of gen_inv_mat_cat_wtL_mseg for dense-grid moderate-Mw FFI:
%   1. Replaces Gsum0 = sqrt(diag(Gmat'*Gmat)) + 1 with scale-invariant
%      Gsum0 = sqrt(sum(Gmat.^2, 1))' + 1e-6 * mean_g (fixes 7x over-damping when ||g_i|| << 1
%      on dense sub-km grids for Mw 5.4 earthquakes!).
%   2. Uses O(M*N) sum(Gmat.^2, 1) instead of O(M*N^2) diag(Gmat'*Gmat).

ps = invPar.ps;
Spar = invPar.Spar;
Gpar = invPar.Gpar;
par = invPar.par;
Sid = Spar(1).Sid;
XW = Gpar.XW;
xlen = invPar.xlen;
Gmat = Gmat(:, 1:xlen);
SG = size(Gmat);
gnorm = sqrt(sum(Gmat.^2, 1))';
eps_g = 1e-6 * max(mean(gnorm), 1e-12);
Gsum0 = gnorm + eps_g;
Gmat2 = zeros(SG(2), SG(2));

if ~isfield(par, 'smoothtype')
    Laptype = 'nor';
else
    Laptype = par.smoothtype;
end

switch Laptype(1:3)
    case 'inv'
        Gsum = 100 ./ Gsum0;
    case 'nor'
        Gsum = Gsum0;
    case 'log'
        Gsum = log10(Gsum0);
end
disp('Generating scale-invariant Laplacian smoothing (local ffi_lib)');

if isempty(XW)
    XW = zeros(1, SG(2));
end
model = gen_model('fort.2');
Miu = model(:, 2).^2 .* model(:, 3) * 1e9;

for nns = 1:length(Spar)
    spar = Spar(nns);
    nx = spar.nx;
    ny = spar.ny;
    sm = spar.sm;
    weight = par.weight * 10^par.weight_power(nns);
    for m = 1:nx
        for n = 1:ny
            weight1 = weight;
            weight2 = weight1;
            psn  = Sparind2psind(Spar, nns, m, n);
            psn1 = Sparind2psind(Spar, nns, m-1, n);
            psn2 = Sparind2psind(Spar, nns, m+1, n);
            psn3 = Sparind2psind(Spar, nns, m, n-1);
            psn4 = Sparind2psind(Spar, nns, m, n+1);
            psary = [psn, psn1, psn2, psn3, psn4];
            miu_ary = zeros(size(psary));
            for nn = 1:length(psary)
                if psary(nn) == 0
                    continue;
                else
                    z = ps(psary(nn), 3);
                    n2 = find(model(:, 4) < z, 1, 'last');
                    if isempty(n2), n2 = 1; end
                    miu_ary(nn) = Miu(n2);
                end
            end
            miu_ary = miu_ary / miu_ary(1);
            for p = 1:sm
                for q = 1:Sid
                    i = Sparind2xind(Spar, nns, m, n, p, q, Sid);
                    if Gsum(i) == 0
                        Gmat2(i, i) = 1;
                    else
                        i1 = Sparind2xind(Spar, nns, m-1, n, p, q, Sid);
                        i2 = Sparind2xind(Spar, nns, m+1, n, p, q, Sid);
                        i3 = Sparind2xind(Spar, nns, m, n-1, p, q, Sid);
                        i4 = Sparind2xind(Spar, nns, m, n+1, p, q, Sid);
                        weight11 = weight1 * Gsum(i);
                        weight22 = weight2 * Gsum(i);
                        if XW(i) == 0
                            Gmat2(i, i) = weight1 + weight2;
                        else
                            if i1 ~= 0 && XW(i1) == 1
                                Gmat2(i, i)  = Gmat2(i, i) + weight11 * miu_ary(2);
                                Gmat2(i, i1) = -weight11;
                            end
                            if i2 ~= 0 && XW(i2) == 1
                                Gmat2(i, i)  = Gmat2(i, i) + weight11 * miu_ary(3);
                                Gmat2(i, i2) = -weight11;
                            end
                            if i3 ~= 0 && XW(i3) == 1
                                Gmat2(i, i)  = Gmat2(i, i) + weight22 * miu_ary(4);
                                Gmat2(i, i3) = -weight22;
                            end
                            if i4 ~= 0 && XW(i4) == 1
                                Gmat2(i, i)  = Gmat2(i, i) + weight22 * miu_ary(5);
                                Gmat2(i, i4) = -weight22;
                            end
                        end
                    end
                end
            end
        end
    end
end
end
