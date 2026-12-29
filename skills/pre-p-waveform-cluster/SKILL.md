---
name: pre-p-waveform-cluster
description: >-
  Methodology for analyzing raw, unprocessed vertical-component P-wave onset
  windows strictly BEFORE the main strong pulse [t_fix - 1.0 s, t_fix): 1-station-
  per-row dual-panel raw atlases, multimodal visual onset refinement (t_fix)
  with mandatory user sign-off, 150-window pure-noise null distribution
  comparison, and multi-feature unsupervised clustering into intuitive
  morphology classes without premature precursor verdicts.
---

# Phase 2 Opt-In: Pre-P 1 s Raw Waveform Onset Refinement & Unsupervised Clustering

> [!CAUTION]
> **STRICT PHASE 2 OPT-IN GATE**: NEVER run this skill automatically during Phase 0 or Phase 1. Activate ONLY after the LLM reviews Phase 1 Stage 1.1 P-wave onset records, identifies concrete visual/quantitative evidence of complex pre-pulse waveforms across near-field stations, presents that evidence to the user, and receives **explicit user approval** (`phase2_opt_in_modules.pre_p_cluster.approved_by_user: true`).

## Non-Negotiable Scientific Rules

1. **Raw Unprocessed Counts ONLY**: Read raw vertical (`HHZ`) SAC/mseed counts without detrending, instrument response removal, or resampling. If auxiliary band-splitting is explicitly requested, use **strictly causal filters ONLY** — NEVER zero-phase `filtfilt` (leaks post-P energy backward before `t_fix` and fabricates artificial precursors!).
2. **Strict Pre-Onset Window Direction**: The clustering window MUST strictly precede the main strong pulse: **`[t_fix - 1.0 s, t_fix)`** (`t_end <= 0.0 s`). Never confuse it with post-P `[A, A + 1.0 s)`.
3. **No Circular Origin-Time Shifts & No Silent Station Deletion**: Retain 100% of valid stations; do NOT subtract an empirical near-station average residual (which would absorb real early signals) and do NOT silently drop stations before clustering.
4. **Understand 1D Travel-Time & Visual-Pick Limitations**: 1D theoretical travel-time errors (`±0.3–1.0 s`) far exceed the `~0.25 s` pre-onset scale and cannot adjudicate precursors; manual picks `A` typically suffer a `"~5% full-amplitude visual threshold"` late bias (`+145–180 ms`), so uniform visual refinement of the main strong pulse start (`t_fix`) is essential.
5. **No Premature Precursor Verdict**: Never declare precursor presence or absence on the user's behalf; report objective morphology clusters, noise-null exceedance percentiles, and spatial/azimuthal distributions.

## 4-Step Closed-Loop Procedure

1. **Raw Inspection Atlas (1 Station per Row)**:
   - Extract raw unprocessed `[t_ref - 1.0, t_ref + 1.0]` counts and render a 1-station-per-row dual-panel PDF: left panel `[t_ref - 1, t_ref + 1]` and right panel `[t_ref - 1, 0]` with independent Y-axis and `10 ms` gridlines.
2. **Pilot `<= 100 km` & Multimodal `t_fix` Refinement (Gate 4)**:
   - Start with `<= 100 km` near stations first. Using multimodal visual inspection (or collaborative review with the user if the host agent is text-only), mark the main strong pulse onset `t_fix` per station.
   - Export `verify_picks.pdf` and obtain explicit **user sign-off on `t_fix`** before running clustering; then expand to the full network with the same review standard.
3. **Multi-Representation Unsupervised Clustering + 150-Window Noise Null**:
   - Compute 150 pure-noise 1 s reference windows per station from pre-event background to quantify per-station noise exceedance (`ptp_F / ptp_null`, percentile).
   - Cluster strictly over **`[t_fix - 1.0, t_fix)`** across multiple noise-normalized inputs (`shape_raw`, `shape_pol`, `snr_log`, `energy_env`, `spectrum`, `segment_ratio`) and algorithms (`K-Means`, `Ward`, `GMM`, `HDBSCAN`).
4. **Multimodal Post-Audit & Intuitive Naming**:
   - Visually verify every cluster assignment (catching subtle turnbacks swallowed by K-Means or baseline drift artifacts) and categorize stations into clear, human-readable morphology types:
     - 平滑单调型 (Smooth monotonic)
     - 单峰回折/平台型 (Single-peak turnback / plateau)
     - 双峰/多峰回折型 (Double / multi-peak turnback)
     - 过零反弹振荡型 (Zero-crossing rebound oscillation)
     - 早段缓坡/弱台阶型 (Early gentle ramp / weak step)
     - 远台早到多周期/过零 Pn 型 (Far-station early Pn)
     - 背景慢漂/谐波干扰 (Background drift / harmonic noise)
   - Publish combined `<=100 km` + full-network report (`MD / DOCX / PDF` via `reportlab`) and complete 1-station-per-row atlas PDF.
