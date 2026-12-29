---
name: quake-report-publisher
description: >-
  Methodology, 12-chapter report template, and quality-assurance checklist for
  synthesizing multi-agency location and focal-mechanism comparisons (strictly
  distinguishing initiation point, centroid, slip centroid, and surface InSAR
  peak with 100% first-motion polarity overlays) and publishing comprehensive
  earthquake reports to Markdown, HTML, PDF (via reportlab, avoiding weasyprint
  ABI conflicts), and DOCX.
---

# Multi-Agency Reconciliation & Publication Report Publisher

## Standard Template
Use [./resources/report_template.md](./resources/report_template.md) as the 12-chapter structural blueprint for comprehensive event synthesis reports.

## Mandatory Scientific & Editorial QA Standards

1. **Explicit Physical Position Attributes Table**: Every multi-agency / multi-method location table MUST tag each coordinate's exact physical meaning so apples and oranges are never confused:
   - **起裂点（Hypocenter / Nucleation Point）** — NonLinLoc / catalog / JointFFI `(Slat, Slon, sdep)`
   - **矩心（Moment Centroid）** — gCAPjoint / USGS W-phase / GCMT
   - **滑移质心（Slip Centroid）** — JointFFI slip-weighted center
   - **地表形变峰值（Surface LOS Peak）** — Sentinel-1 / NISAR / LT-1 observed or modeled peak
2. **100% First-Motion Overlay on Multi-Agency Mechanisms**: Plot ALL valid station polarities on every beachball (SKHASH, gCAPjoint, USGS, CENC/agency, InSAR MC200, JointFFI) and tabulate exact **Kagan angle** + **polarity match rate (%)**.
3. **Forbidden Terminology Audit**: Scan the final Markdown before exporting and ensure zero occurrences of imprecise phrases such as `"瞬时破裂"` (replace with `"短时破裂"` or `"紧凑单脉冲破裂"`).
4. **Figure Integrity Audit**:
   - Every embedded figure path exists and renders at `>= 300 DPI`.
   - InSAR multi-panel figures share one symmetric zero-white colorbar (`0 = pure white`).
   - Main slip distribution uses `1:1` physical aspect and verified upward-pointing thrust arrows.
   - CAP and JointFFI 3-in-1 sheets display 100% of inverted waveforms.
   - No internal code abbreviations or raw variable names left in publication figure titles/legends.
5. **Reliable Multi-Format Export (Linux x86_64)**:
   - Export `.md` → `.html` → `.pdf` using pure-Python **`reportlab`** (or headless `chromium` / `pandoc + xelatex`) — **NEVER `weasyprint`** inside Conda environments prone to `libpango` ABI crashes.
   - Export `.docx` via `python-docx` with embedded high-resolution figures and styled tables.
