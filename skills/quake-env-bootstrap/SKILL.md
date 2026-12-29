---
name: quake-env-bootstrap
description: >-
  On-demand Linux x86_64 machine environment audit, software discovery, and
  open-source substitution advisor for quake-source-studio (e.g., GAMMA ->
  GMTSAR/ISCE3/GUNW, MATLAB -> WASP/Python okada_wrapper). Run ONLY when setting
  up on a new Linux x86_64 machine, migrating environments, diagnosing missing
  binaries, or when the user explicitly requests a software check — NOT on every
  earthquake event run.
---

# Quake Environment Bootstrap & Open-Source Substitution Advisor (Linux x86_64)

This skill is an **opt-in / one-time-per-machine initialization tool** targeting **Linux x86_64**. It dynamically discovers installed Conda environments and seismology/InSAR toolchains without hardcoded user paths, evaluates **open-source substitutes whenever commercial or primary software is missing** (e.g., `GAMMA -> GMTSAR / ISCE2 / ISCE3 / NASA GUNW`, `MATLAB JointFFI -> USGS WASP`, `MATLAB GBIS -> Python okada_wrapper`), and caches the machine profile to **`~/.config/quake-source-studio/env.json`**.

> [!NOTE]
> Once `~/.config/quake-source-studio/env.json` exists on a Linux x86_64 workstation, routine earthquake runs reuse the cached profile directly and do **NOT** invoke this skill again unless the environment changes or the user asks.

## Procedure

### Step 1: Run Dynamic Probe & Cache Profile
Run the bundled probe script relative to this skill directory:

```bash
python3 ./scripts/probe_env_and_alternatives.py --save-profile
```

Pass `--search-roots /custom/software/dir` if tools live outside `PATH`, `~/software`, `/opt`, or Conda/Mamba environments.

### Step 2: Review Open-Source Substitution Matrix
Inspect [software_alternatives_matrix.md](./references/software_alternatives_matrix.md) and present a concise readiness summary to the user:
- **`OPTIMAL`**: Primary tool found and ready.
- **`OSS_FALLBACK_READY`**: Commercial or primary tool absent, and a locally installed **open-source substitute** is ready (e.g., `GMTSAR` replacing `GAMMA`, `Python okada_wrapper` replacing MATLAB `GBIS/okada85`, `HYPOINVERSE` replacing `NonLinLoc`).
- **`MISSING_INSTALL_OSS`**: Neither primary nor local substitute found; list the cleanest open-source installation or zero-local-install cloud product (e.g., `USGS WASP`, `NASA ISCE3` / `NISAR L2 GUNW`, `ASF HyP3`).

### Step 3: Confirm Strategy Before Event Runs
Ask the user whether to proceed directly with the active open-source substitute(s) or install a missing package into an isolated Conda environment, and verify `recommended_matlab_workers` / `recommended_python_workers` match the machine's RAM and CPU budget.
