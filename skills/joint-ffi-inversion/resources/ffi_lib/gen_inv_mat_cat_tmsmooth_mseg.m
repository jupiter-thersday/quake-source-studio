function Gmat2 = gen_inv_mat_cat_tmsmooth_mseg(Gmat, ~, invPar)
% Preallocated local version of gen_inv_mat_cat_tmsmooth_mseg (bit-exact with FFM_bin, no O(N^2) cat).
Spar = invPar.Spar;
Gpar = invPar.Gpar;
Sid = Spar(1).Sid;
XW = Gpar.XW;
xlen = invPar.xlen;
Gmat = Gmat(:, 1:xlen);
SG = size(Gmat);
Gsum = sqrt(sum(Gmat.^2, 1))';
disp('Caternating Time smoothing (local fast)');
if isempty(XW)
    XW = zeros(1, SG(2));
end

total_rows = 0;
for nns = 1:length(Spar)
    total_rows = total_rows + Spar(nns).nx * Spar(nns).ny * Spar(nns).sm * Sid;
end
Gmat2 = zeros(total_rows, SG(2));
row_ptr = 1;

for nns = 1:length(Spar)
    spar = Spar(nns);
    nx = spar.nx;
    ny = spar.ny;
    sm = spar.sm;
    weight = invPar.par.tm_weight;

    nl = SG(2);
    blk_r = sm * Sid;
    T0 = zeros(blk_r, nl);
    r = 0;
    for k = 1:sm
        for p = 1:Sid
            r = r + 1;
            ii = (k - 1) * Sid + p;
            temp = zeros(1, sm * Sid);
            if k == sm
                temp(1) = 1;
            else
                temp(1:5) = [-1 0 2 0 -1];
            end
            T0(r, :) = fit_ary(temp, ii, nl);
        end
    end
    for m = 1:nx
        for n = 1:ny
            i = Sparind2xind(Spar, nns, m, n, 1, 1, Sid);
            T = fit_ary2d(T0, i - 1, SG(2));
            Gmat2(row_ptr : row_ptr + blk_r - 1, :) = T * (weight * Gsum(i));
            row_ptr = row_ptr + blk_r;
        end
    end
end
end
