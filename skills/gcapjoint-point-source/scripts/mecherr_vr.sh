#!/usr/bin/env bash
# Built-in gCAPjoint1.0 style GMT6 Depth vs Variance Reduction (VR %) beachball plot
# Upgrades mecherr.sh by plotting VR (%) on the Y-axis instead of raw RMS mismatch,
# highlighting the optimal maximum-VR depth with a red beachball and vertical dashed line.
# Usage: bash mecherr_vr.sh <data_dir_with_out_files> <model_prefix> <out_prefix> <title>
set -e
# Ensure GMT 6 and SAC are on PATH (override via QSS_SEISMO_BIN / QSS_SAC_BIN if needed)
[ -n "${QSS_SEISMO_BIN:-}" ] && export PATH="$QSS_SEISMO_BIN:$PATH"
[ -n "${QSS_SAC_BIN:-}" ] && export PATH="$QSS_SAC_BIN:$PATH"

DATADIR="$1"
PREFIX="$2"
OUTPFX="$3"
TITLE="${4:-Depth vs. Variance Reduction (VR%)}"

TMPD=$(mktemp -d)
trap "rm -rf $TMPD" EXIT

"${QSS_PYTHON:-python3}" - "$DATADIR" "$PREFIX" "$TMPD" <<'PY'
import sys, glob, re, os
dd, pfx, td = sys.argv[1], sys.argv[2], sys.argv[3]
rows = []
for fn in sorted(glob.glob(os.path.join(dd, f"{pfx}_*.out"))):
    base = os.path.basename(fn)
    m = re.match(rf"^{re.escape(pfx)}_(\d+)\.out$", base)
    if not m:
        continue
    dep = int(m.group(1))
    txt = open(fn).read().splitlines()
    if len(txt) < 3:
        continue
    l0 = txt[0].split()
    l1 = txt[1].split()
    l2 = txt[2].split()
    mw = float(l0[9])
    vr = float(l1[3])
    # MomentTensor = M0 m11 m12 m13 m22 m23 m33 (NED -> RTP: mrr=m33, mtt=m11, mff=m22, mrt=m13, mrf=-m23, mtf=-m12)
    # Matches gcap_plt.pl / mecherr.sh exact convention: @tensor[9,4,7,6], -tensor[8], -tensor[5]
    # In l2: [0]='#', [1]='MomentTensor', [2]='=', [3]=M0, [4]=m11, [5]=m12, [6]=m13, [7]=m22, [8]=m23, [9]=m33
    mrr = float(l2[9]); mtt = float(l2[4]); mff = float(l2[7])
    mrt = float(l2[6]); mrf = -float(l2[8]); mtf = -float(l2[5])
    rows.append((dep, vr, mw, mrr, mtt, mff, mrt, mrf, mtf))

rows.sort(key=lambda x: x[0])
best = max(rows, key=lambda x: x[1])
dmin, dmax = rows[0][0], rows[-1][0]
vr_min = min(r[1] for r in rows)
vr_max = max(r[1] for r in rows)
span = max(vr_max - vr_min, 5.0)
y1 = max(0.0, vr_min - 0.16 * span)
y2 = min(100.0, vr_max + 0.20 * span)
dy = 2 if (y2 - y1) <= 18 else (5 if (y2 - y1) <= 45 else 10)

with open(os.path.join(td, "curve.dat"), "w") as f:
    for r in rows:
        f.write(f"{r[0]} {r[1]:.3f}\n")
with open(os.path.join(td, "meca_all.dat"), "w") as f:
    for r in rows:
        if r[0] == best[0]:
            continue
        f.write(f"{r[0]} {r[1]:.3f} 10 {r[3]:.4f} {r[4]:.4f} {r[5]:.4f} {r[6]:.4f} {r[7]:.4f} {r[8]:.4f} 25 {r[0]} {r[1]:.3f} {r[2]:.2f}\n")
with open(os.path.join(td, "meca_best.dat"), "w") as f:
    r = best
    f.write(f"{r[0]} {r[1]:.3f} 10 {r[3]:.4f} {r[4]:.4f} {r[5]:.4f} {r[6]:.4f} {r[7]:.4f} {r[8]:.4f} 25 {r[0]} {r[1]:.3f} {r[2]:.2f}\n")
with open(os.path.join(td, "dash.dat"), "w") as f:
    f.write(f"{best[0]} {y1:.2f}\n{best[0]} {best[1]:.3f}\n")
with open(os.path.join(td, "meta.sh"), "w") as f:
    f.write(f"RBOX='{dmin-1}/{dmax+1}/{y1:.2f}/{y2:.2f}'\n")
    f.write(f"DY='{dy}'\n")
    f.write(f"BEST_D='{best[0]}'\n")
    f.write(f"BEST_VR='{best[1]:.1f}'\n")
    f.write(f"BEST_MW='{best[2]:.2f}'\n")
    f.write(f"BOX_X='{dmax + 0.65:.2f}'\n")
    f.write(f"BOX_Y='{y2 - 0.05 * (y2 - y1):.2f}'\n")
PY

source "$TMPD/meta.sh"
PS="$TMPD/mecherr_vr.ps"
gmt gmtset FONT_ANNOT_PRIMARY=10p,Helvetica FONT_LABEL=12p,Helvetica-Bold FONT_TITLE=13p,Helvetica-Bold MAP_FRAME_PEN=1.0p

gmt psxy "$TMPD/curve.dat" -R"$RBOX" -JX13c/11c -W1.2p,120/120/120 -Bxa2f1+l"Depth (km)" -Bya${DY}f1+l"Variance Reduction (%)" -BWSne+t"$TITLE" -P -K > "$PS"
gmt psxy "$TMPD/dash.dat" -R -J -W1.0p,200/30/30,dashed -O -K >> "$PS"
gmt psmeca "$TMPD/meca_all.dat" -R -J -Sm0.58c+f8.5p,Helvetica,black -G60/60/60 -L0.5p,black -O -K >> "$PS"
gmt psmeca "$TMPD/meca_best.dat" -R -J -Sm0.66c+f9p,Helvetica-Bold,180/0/0 -G210/35/35 -L0.7p,black -O -K >> "$PS"
echo "$BOX_X $BOX_Y Best: z = ${BEST_D} km, VR = ${BEST_VR}%, Mw = ${BEST_MW}" | gmt pstext -R -J -F+f10p,Helvetica-Bold,180/0/0+jTR -C0.18c/0.12c -Gwhite@10 -W0.6p,180/0/0 -O >> "$PS"

gmt psconvert "$PS" -Tg -A+m0.4c -E300 -F"$OUTPFX"
gmt psconvert "$PS" -Tf -A+m0.4c -F"$OUTPFX"
echo "Generated ${OUTPFX}.png and ${OUTPFX}.pdf (Best z=${BEST_D} km, VR=${BEST_VR}%, Mw=${BEST_MW})"
