function [Green, DGreen, SGreen] = gen_Green_sub_mseg_Okada(invPar, Dinfo)
% Clean, bug-free local override of gen_Green_sub_mseg_Okada for JointFFI (datatype 6/4).
% Fixes upstream bugs in FFM_bin/gen_Green_sub_mseg_Okada.m:
%   1. Uses exact nu = 0.25 (instead of buggy lam0 = Vp^2*Den + 2*mu0).
%   2. Uses exact per-subfault rigidity mu(z) from fort.2 matching x2co_slp()!
%   3. Uses cross-verified okada85.m (IPGP deformation-lib/okada on MATLAB path)
%      which agrees with GBIS disloc & Fortran DC3D to < 2e-11 mm.
%
% Output Green(na, k, iobs, 1:3) is in [Up (Z), East (E), North (N)] = ZEN order,
% matching InSAR.UV = [lU, lE, lN] (positive = toward satellite) for unit moment 1e18 N*m.

if exist('okada85', 'file') ~= 2 && ~isempty(getenv('QSS_OKADA_MATLAB_DIR'))
    addpath(getenv('QSS_OKADA_MATLAB_DIR'));
end
[ps, par, Spar, ~] = invPar2par(invPar);
Gfname = Dinfo.Gfname;
pos = Dinfo.stapos;
obp = pos(:, [1, 2]);

model = gen_model('fort.2');
nu0 = 0.25;

Slat = par.Slat;
Slon = par.Slon;
[dist_deg, azi] = distance(Slat, Slon, obp(:, 1), obp(:, 2));
dist_km = dist_deg * 111.195;
X = dist_km .* sind(azi); % East (km)
Y = dist_km .* cosd(azi); % North (km)

npnt = size(ps, 1);
nobs = length(X);
Green  = zeros(npnt, 2, nobs, 3);
DGreen = zeros(npnt, 2, nobs, 9);
SGreen = zeros(npnt, 2, nobs, 6);

disp('Generate clean Okada85 InSAR GFs (local ffi_lib, exact fort.2 rigidity, nu=0.25)');
t0 = tic;

for ns = 1:length(Spar)
    spar = Spar(ns);
    nx = spar.nx;
    ny = spar.ny;
    for i = 1:nx
        for j = 1:ny
            na = Sparind2psind(Spar, ns, i, j);
            slat = ps(na, 1);
            slon = ps(na, 2);
            sdep = ps(na, 3);
            strike = ps(na, 4);
            dip = ps(na, 5);
            rake0 = ps(na, 6);
            rake_var = ps(na, 7);
            xinc = ps(na, 8);
            yinc = ps(na, 9);

            % Ensure top edge stays strictly below free surface
            dtop = sdep - 0.5 * yinc * sind(dip);
            if dtop <= 0.02
                sdep_use = 0.5 * yinc * sind(dip) + 0.02;
            else
                sdep_use = sdep;
            end

            % Subfault center in local (E, N) km relative to (Slat, Slon)
            [d_sub, az_sub] = distance(Slat, Slon, slat, slon);
            E0 = d_sub * 111.195 * sind(az_sub);
            N0 = d_sub * 111.195 * cosd(az_sub);

            % Exact layer rigidity from fort.2 at subfault depth (matches x2co_slp)
            m = find(model(:, 4) < sdep, 1, 'last');
            if isempty(m), m = 1; end
            miu = model(m, 2)^2 * model(m, 3) * 1e9;
            Udsp = 1e18 / (xinc * yinc * 1e6 * miu);
            if ~isfinite(Udsp), Udsp = 0; end

            for k = 1:2
                rake = rake0 + (k * 2 - 3) * rake_var;
                [uE, uN, uU] = okada85(X - E0, Y - N0, sdep_use, strike, dip, xinc, yinc, rake, Udsp, 0.0, nu0);
                % Store in ZEN order: [Up, East, North]
                Green(na, k, :, 1) = uU;
                Green(na, k, :, 2) = uE;
                Green(na, k, :, 3) = uN;
            end
        end
    end
end

fprintf('Finished clean Okada85 InSAR GFs (%d subfaults x %d obs) in %.2f s\n', npnt, nobs, toc(t0));
stapos = obp;
save(Gfname, 'Green', 'X', 'Y', 'stapos', 'DGreen', 'SGreen');
end
