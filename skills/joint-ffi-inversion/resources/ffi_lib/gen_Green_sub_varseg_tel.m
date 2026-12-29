function gen_Green_sub_varseg_tel(invPar, Dinfo)
% Local enhanced & accelerated version of gen_Green_sub_varseg_tel for dense-grid HF FFI:
%   1. Uses dt = fpar.Tel_delta (e.g. 0.20 s, Nyquist 2.5 Hz) instead of hardcoded 0.5 s.
%   2. Uses ifilter = 0 (clean unfiltered green3 response).
%   3. Fixes sprintf('%d', tsm) -> sprintf('%.3f', tsm) for fine Shftm (0.20-0.50 s).
%   4. Caches green3 runs by identical (strike, dip, raket, H0) when Tel_varmodel==0:
%      on a planar 16x16 grid this cuts green3 calls from 512 to 32 (16x speedup, bit-exact!).

tel_dat_name = Dinfo.fname;
ps = invPar.ps;
Spar = invPar.Spar;
fpar = invPar.fpar;

if ~strcmp(tel_dat_name, 'fort.1')
    copyfile(tel_dat_name, 'fort.1');
end
segnum = length(Spar);
GFdir = [Dinfo.Gfname, 'GF_dir'];
if ~exist(GFdir, 'dir')
    mkdir(GFdir);
end

copyfile('fort.2', 'fort.2.orig');
disp('Generating fine-dt cached GFs for Tel (local ffi_lib)');
tic;
nlen = sum(invPar.pslen);

dt = fpar.Tel_delta;
if isfield(fpar, 'Tel_ifilter')
    ifilter = fpar.Tel_ifilter;
else
    ifilter = 0;
end
use_varmodel = isfield(fpar, 'Tel_varmodel') && fpar.Tel_varmodel == 1;

cache_map = containers.Map('KeyType', 'char', 'ValueType', 'char');
n_computed = 0;
n_copied = 0;

for ns = 1:segnum
    spar = Spar(ns);
    nx = spar.nx;
    ny = spar.ny;
    timelength = max(fpar.Tel_tl + 20.0, 50.0);
    tsm = spar.tsm;
    lt = timelength / dt;
    fct = [128 256 512 1024 2048];
    n = find(fct >= lt, 1, 'first');
    nt = fct(n);
    if ~isfield(spar, 'Kin')
        spar.Kin = 1;
    end
    if spar.Kin == 1
        for j = 1:ny
            for i = 1:nx
                psind = Sparind2psind(Spar, ns, i, j);
                sdep = ps(psind, 3);
                strike = ps(psind, 4);
                dip = ps(psind, 5);
                rake = ps(psind, 6);
                rake_var = ps(psind, 7);
                if use_varmodel
                    modelname = sprintf('Tel_model/fort.2.%03d', psind);
                    copyfile(modelname, 'fort.2');
                end
                for k = 1:2
                    H0 = sdep;
                    raket = rake + (2*k - 3) * rake_var;
                    outname = [GFdir, '/Tel_green_', num2str_int(psind, 3), '_', num2str(k)];
                    cache_key = sprintf('%d_%.3f_%.2f_%.2f_%.2f_%.4f_%.3f', nt, dt, strike, dip, raket, H0, tsm);
                    if ~use_varmodel && isKey(cache_map, cache_key)
                        src_file = cache_map(cache_key);
                        copyfile(src_file, outname);
                        n_copied = n_copied + 1;
                    else
                        % NT DT STK DIP SLIP H0 DK NK K0 IFILT T1 ms
                        i_green = sprintf('%d %.3f %.2f %.2f %.2f %.4f 1 1 %d %d %.3f 1', ...
                            nt, dt, strike, dip, raket, H0, 1, ifilter, tsm);
                        gname = ['i_green3_', num2str_int(psind, 3)];
                        fid = fopen(gname, 'w');
                        fprintf(fid, '%s\n', i_green);
                        fclose(fid);
                        [st_cmd, ~] = system(sprintf('green3 < %s > /dev/null 2>&1', gname));
                        if st_cmd ~= 0
                            error('green3 failed for psind=%d k=%d (H0=%.4f)', psind, k, H0);
                        end
                        if exist(outname, 'file')
                            delete(outname);
                        end
                        movefile('fort.33', outname);
                        delete(gname);
                        if ~use_varmodel
                            cache_map(cache_key) = outname;
                        end
                        n_computed = n_computed + 1;
                    end
                end
            end
        end
    end
end
copyfile('fort.2.orig', 'fort.2');
fprintf('Generated %d x 2 green3 GFs (%d computed, %d cached; nt=%d, dt=%.2fs, ifilter=%d, tsm=%.3fs) in %.1fs\n', ...
    nlen, n_computed, n_copied, nt, dt, ifilter, tsm, toc);
end
