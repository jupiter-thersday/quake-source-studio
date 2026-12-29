#!/usr/bin/env python3
"""On-demand Linux x86_64 environment probe, glibc/HPC check, and open-source substitution advisor."""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PLUGIN_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PROFILE_PATH = Path.home() / ".config" / "quake-source-studio" / "env.json"


def detect_linux_x86_hardware(workdir: Path) -> Dict[str, Any]:
    sys_name = platform.system()
    arch = platform.machine()
    cpu_count = os.cpu_count() or 4
    ram_gb = 0.0
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    ram_gb = round(int(line.split()[1]) / (1024 * 1024), 1)
                    break
    except Exception:
        pass
    home_free_gb = round(shutil.disk_usage(Path.home()).free / (1024 ** 3), 1)
    work_target = workdir if workdir.exists() else Path.cwd()
    work_free_gb = round(shutil.disk_usage(work_target).free / (1024 ** 3), 1)
    rec_matlab = max(2, min(32, cpu_count // 2, int(ram_gb // 6) if ram_gb > 0 else 8))
    rec_python = max(2, min(32, cpu_count // 2))
    return {
        "hostname": platform.node(),
        "os": f"{sys_name} {platform.release()} ({arch})",
        "is_linux_x86_64": (sys_name == "Linux" and arch in ("x86_64", "amd64")),
        "cpu_count": cpu_count,
        "ram_gb": ram_gb,
        "home_disk_free_gb": home_free_gb,
        "workdir_checked": str(work_target.resolve()),
        "workdir_disk_free_gb": work_free_gb,
        "prefer_cloud_sar_due_to_disk": work_free_gb < 100.0,
        "recommended_matlab_workers": rec_matlab,
        "recommended_python_workers": rec_python,
    }


def detect_hpc_and_system_deps() -> Dict[str, Any]:
    return {
        "has_env_modules": bool(os.environ.get("MODULESHOME") or shutil.which("modulecmd") or Path("/etc/profile.d/modules.sh").exists()),
        "has_slurm": bool(shutil.which("squeue") or shutil.which("sbatch")),
        "has_csh_tcsh": bool(shutil.which("csh") or shutil.which("tcsh")),
        "has_gcc": bool(shutil.which("gcc")),
        "has_gfortran": bool(shutil.which("gfortran")),
        "has_cmake": bool(shutil.which("cmake")),
        "http_proxy_set": bool(os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy") or os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")),
    }


def discover_conda_envs() -> Dict[str, str]:
    """Dynamically discover all Conda/Mamba/venv Python interpreters regardless of env name."""
    envs: Dict[str, str] = {}
    for mgr in ("mamba", "conda"):
        mgr_bin = shutil.which(mgr)
        if not mgr_bin:
            continue
        try:
            res = subprocess.run([mgr_bin, "info", "--envs", "--json"], capture_output=True, text=True, timeout=8)
            if res.returncode == 0:
                for p_str in json.loads(res.stdout).get("envs", []):
                    p = Path(p_str)
                    py = p / "bin" / "python"
                    if py.exists():
                        envs[p.name] = str(py)
        except Exception:
            pass

    roots = [
        Path.home() / "software" / "miniforge3" / "envs",
        Path.home() / "miniforge3" / "envs",
        Path.home() / "miniconda3" / "envs",
        Path.home() / "anaconda3" / "envs",
        Path("/opt/conda/envs"),
        Path("/opt/miniforge3/envs"),
    ]
    for env_var in ("MAMBA_ROOT_PREFIX", "CONDA_ROOT"):
        v = os.environ.get(env_var)
        if v:
            roots.append(Path(v) / "envs")
    if os.environ.get("CONDA_PREFIX"):
        cp = Path(os.environ["CONDA_PREFIX"])
        if (cp / "bin" / "python").exists():
            envs.setdefault(cp.name, str(cp / "bin" / "python"))

    for root in roots:
        if root.is_dir():
            for p in sorted(root.iterdir()):
                py = p / "bin" / "python"
                if p.is_dir() and py.exists():
                    envs.setdefault(p.name, str(py))
    return envs


def check_python_pkg(python_bin: Optional[str], module_name: str, sim_missing: set[str], key: str) -> bool:
    if key in sim_missing or not python_bin:
        return False
    try:
        res = subprocess.run([python_bin, "-c", f"import {module_name}"], capture_output=True, timeout=6)
        return res.returncode == 0
    except Exception:
        return False


def find_env_with_pkg(conda_envs: Dict[str, str], preferred_names: List[str], module_name: str, sim_missing: set[str], key: str) -> Optional[str]:
    """Match any Conda env containing the target Python package rather than relying solely on env name."""
    if key in sim_missing:
        return None
    ordered: List[str] = []
    for nm in preferred_names:
        if nm in conda_envs:
            ordered.append(conda_envs[nm])
    for nm, py in conda_envs.items():
        if py not in ordered:
            ordered.append(py)
    sys_py = shutil.which("python3")
    if sys_py and sys_py not in ordered:
        ordered.append(sys_py)
    for py in ordered:
        if check_python_pkg(py, module_name, sim_missing, key):
            return py
    return None


def verify_elf_runnable(binary_path: Optional[str]) -> Tuple[bool, str]:
    """Verify Linux x86_64 ELF has no missing shared libs / GLIBC errors via ldd."""
    if not binary_path or not Path(binary_path).exists():
        return False, "missing"
    ldd_bin = shutil.which("ldd")
    if not ldd_bin:
        return True, "ldd_unavailable_unchecked"
    try:
        res = subprocess.run([ldd_bin, binary_path], capture_output=True, text=True, timeout=5)
        out = res.stdout + "\n" + res.stderr
        if "not found" in out or "GLIBC_" in res.stderr:
            return False, "glibc_or_shared_lib_mismatch"
        return res.returncode == 0, "ok"
    except Exception as exc:
        return False, f"ldd_error:{exc}"


def build_search_roots(extra_roots: List[str]) -> List[Path]:
    roots = [Path.home() / "software", Path.home() / "opt", Path("/opt"), Path("/usr/local")]
    for env_var in ("QSS_SOFTWARE_ROOT", "SEISMO_SOFTWARE_ROOT"):
        v = os.environ.get(env_var)
        if v:
            roots.insert(0, Path(v).expanduser())
    for r in extra_roots:
        roots.insert(0, Path(r).expanduser())
    uniq: List[Path] = []
    for r in roots:
        if r.exists() and r not in uniq:
            uniq.append(r)
    return uniq


def find_first(candidates: List[str], sim_missing: set[str], key: str) -> Optional[str]:
    if key in sim_missing:
        return None
    for c in candidates:
        if not c:
            continue
        if "*" in c:
            for hit in sorted(glob.glob(os.path.expanduser(c)), reverse=True):
                if os.path.exists(hit):
                    return hit
        elif "/" in c:
            p = Path(os.path.expanduser(c))
            if p.exists():
                return str(p)
        else:
            found = shutil.which(c)
            if found:
                return found
    return None


def probe_all(extra_roots: List[str], sim_missing: set[str], workdir: Path) -> Dict[str, Any]:
    hw = detect_linux_x86_hardware(workdir)
    sys_deps = detect_hpc_and_system_deps()
    conda_envs = discover_conda_envs()
    roots = build_search_roots(extra_roots)

    def in_roots(rel: str) -> List[str]:
        return [str(r / rel) for r in roots]

    # Package-driven Python env resolution (works regardless of user's env naming)
    seismo_py = None if "seismo_python" in sim_missing else (
        find_env_with_pkg(conda_envs, ["seismo", "obspy", "seis", "geo"], "obspy", sim_missing, "obspy")
        or conda_envs.get("seismo")
        or shutil.which("python3")
    )
    insar_py = None if "insar_python" in sim_missing else (
        find_env_with_pkg(conda_envs, ["insar", "seismo"], "okada_wrapper", sim_missing, "okada_wrapper")
        or conda_envs.get("insar")
        or seismo_py
    )
    skhash_py = None if "skhash_python" in sim_missing else (
        find_env_with_pkg(conda_envs, ["skhash"], "SKHASH", sim_missing, "skhash_pkg")
        or conda_envs.get("skhash")
    )

    matlab_cands = [
        "matlab",
        os.path.join(os.environ.get("MATLAB_ROOT", ""), "bin", "matlab") if os.environ.get("MATLAB_ROOT") else "",
        "/usr/local/MATLAB/*/bin/matlab",
        "/opt/MATLAB/*/bin/matlab",
        "/opt/matlab/*/bin/matlab",
        "/home/*/app/matlab/*/bin/matlab",
    ] + in_roots("matlab/*/bin/matlab")

    nlloc_path = find_first([str(PLUGIN_ROOT / "skills/hypocenter-firstmotion/bin/NLLoc"), "NLLoc"], sim_missing, "nlloc")
    nlloc_ok, nlloc_abi = verify_elf_runnable(nlloc_path)

    tools: Dict[str, Optional[str]] = {
        "seismo_python": seismo_py,
        "insar_python": insar_py,
        "skhash_python": skhash_py,
        "gcap": find_first(in_roots("gCAPjoint1.0/bin/gcap") + ["gcap"], sim_missing, "gcap"),
        "tel4": find_first(in_roots("gCAPjoint1.0/bin/tel4") + ["tel4"], sim_missing, "tel4"),
        "fk_cap": find_first(in_roots("fk/fk.pl") + ["fk.pl"], sim_missing, "fk_cap"),
        "syn_cap": find_first(in_roots("fk/syn") + ["syn"], sim_missing, "syn_cap"),
        "green3": find_first(in_roots("fft/local/bin/green3") + ["green3"], sim_missing, "green3"),
        "fk_ffi": find_first(in_roots("fft/local/bin/fk.pl"), sim_missing, "fk_ffi"),
        "edgrn2": find_first(in_roots("fft/local/bin/edgrn2.0") + ["edgrn2.0"], sim_missing, "edgrn2"),
        "edcmp2": find_first(in_roots("fft/local/bin/edcmp2.0") + ["edcmp2.0"], sim_missing, "edcmp2"),
        "fft_matlab_dir": find_first(in_roots("fft/matlab_bin"), sim_missing, "fft_matlab_dir"),
        "matlab": find_first(matlab_cands, sim_missing, "matlab"),
        "nlloc": nlloc_path if nlloc_ok else None,
        "nlloc_abi_status": nlloc_abi,
        "hyp140": find_first(in_roots("LOC-FLOW/bin/hyp1.40") + ["hyp1.40"], sim_missing, "hyp140"),
        "skhash_bin": find_first(in_roots("SKHASH/bin/SKHASH") + ["SKHASH"], sim_missing, "skhash_bin"),
        "gmtsar_env": find_first(in_roots("GMTSAR/env.sh") + ["p2p_S1_TOPS_Frame.csh"], sim_missing, "gmtsar"),
        "gamma_env": find_first(in_roots("gamma/gamma_env.sh") + ["par_NISAR_RSLC"], sim_missing, "gamma"),
        "isce2": find_first(["topsApp.py"], sim_missing, "isce2"),
        "isce3": find_first(["isce3"], sim_missing, "isce3"),
        "snap_gpt": find_first(["gpt"], sim_missing, "snap_gpt"),
        "gbis_dir": find_first(in_roots("GBIS"), sim_missing, "gbis"),
        "okada_matlab_dir": find_first(in_roots("OKADA/deformation-lib/okada"), sim_missing, "okada_matlab"),
        "gmt": find_first([str(Path(seismo_py).parent / "gmt") if seismo_py else "", "gmt"], sim_missing, "gmt"),
        "sac": find_first(in_roots("sac/bin/sac") + ["sac"], sim_missing, "sac"),
        "pose_dir": find_first(in_roots("POSE_v1.1"), sim_missing, "pose"),
        "eqt_dir": find_first(in_roots("EQTransformer"), sim_missing, "eqt"),
        "wasp": find_first(["wasp", "manage_ffm"], sim_missing, "wasp"),
        "surf96": find_first(["surf96", "sdisp96"], sim_missing, "cps"),
        "chromium": find_first(["chromium", "chromium-browser", "google-chrome", "wkhtmltopdf"], sim_missing, "chromium"),
        "pandoc": find_first(["pandoc"], sim_missing, "pandoc"),
        "ffi_lib_dir": str(PLUGIN_ROOT / "skills/joint-ffi-inversion/resources/ffi_lib"),
        "jb_ref_dir": str(PLUGIN_ROOT / "skills/joint-ffi-inversion/resources/jb_ref"),
        "nlloc_bin_dir": str(PLUGIN_ROOT / "skills/hypocenter-firstmotion/bin"),
    }

    py_pkgs = {
        "obspy": check_python_pkg(seismo_py, "obspy", sim_missing, "obspy"),
        "scipy": check_python_pkg(seismo_py, "scipy", sim_missing, "scipy"),
        "pygmt": check_python_pkg(seismo_py, "pygmt", sim_missing, "pygmt"),
        "reportlab": check_python_pkg(seismo_py, "reportlab", sim_missing, "reportlab"),
        "docx": check_python_pkg(seismo_py, "docx", sim_missing, "python-docx"),
        "okada_wrapper": check_python_pkg(insar_py, "okada_wrapper", sim_missing, "okada_wrapper"),
        "mtuq": check_python_pkg(seismo_py, "mtuq", sim_missing, "mtuq"),
        "pyrocko": check_python_pkg(seismo_py, "pyrocko", sim_missing, "pyrocko"),
        "seisbench": check_python_pkg(seismo_py, "seisbench", sim_missing, "seisbench"),
        "disba": check_python_pkg(seismo_py, "disba", sim_missing, "disba"),
    }

    creds = {
        "earthdata_netrc": (Path.home() / ".netrc").exists(),
        "cdse_env": (Path.home() / ".cdse_env").exists(),
    }

    capabilities: Dict[str, Dict[str, Any]] = {}

    def register(name: str, primary_ok: bool, primary_label: str, primary_license: str, oss_detected: List[str], oss_recommendations: List[str]):
        if primary_ok:
            status, active = "OPTIMAL", primary_label
        elif oss_detected:
            status, active = "OSS_FALLBACK_READY", oss_detected[0]
        else:
            status, active = "MISSING_INSTALL_OSS", "NONE"
        capabilities[name] = {
            "status": status,
            "primary_license": primary_license,
            "active_backend": active,
            "primary": primary_label,
            "detected_open_source_substitutes": oss_detected,
            "recommended_open_source_substitutes": oss_recommendations,
        }

    register(
        "sar_insar_cband_and_general",
        bool(tools["gmtsar_env"] and sys_deps["has_csh_tcsh"]),
        "GMTSAR v6.6 + SNAPHU (open-source)",
        "open-source",
        [x for x, ok in [("GAMMA D-InSAR [commercial]", bool(tools["gamma_env"])), ("ISCE2 topsApp [OSS]", bool(tools["isce2"])), ("ESA SNAP gpt [OSS]", bool(tools["snap_gpt"]))] if ok],
        ["GMTSAR (requires csh/tcsh; OSS substitute for commercial GAMMA)", "ISCE2 topsApp", "Cloud ASF HyP3 / COMET LiCSAR (recommended if disk < 100 GB)"],
    )
    register(
        "sar_insar_nisar_lband",
        bool(tools["gamma_env"]),
        "GAMMA 2024/2025 + gww (commercial)",
        "commercial",
        [x for x, ok in [("NASA ISCE3 [OSS]", bool(tools["isce3"])), ("GMTSAR [OSS, C/L-band alt]", bool(tools["gmtsar_env"]))] if ok],
        ["Official NASA NISAR L2 GUNW products via ASF (zero commercial license / low disk)", "NASA ISCE3 (official open-source NISAR processor)"],
    )
    register(
        "finite_fault_inversion",
        bool(tools["matlab"] and tools["fft_matlab_dir"] and tools["green3"]),
        "JointFFI (ffi_lib + MATLAB [verify license/PCT] + green3/fk3.2)",
        "commercial_runtime",
        [x for x, ok in [("USGS WASP [OSS Python/Fortran FFI]", bool(tools["wasp"])), ("Pyrocko/Kite [OSS static slip]", py_pkgs["pyrocko"])] if ok],
        ["USGS WASP (open-source Python/Fortran multi-source FFI replacing MATLAB JointFFI)", "Pyrocko/Kite (open-source static slip)"],
    )
    register(
        "insar_okada_and_layered",
        bool(tools["okada_matlab_dir"] and tools["gbis_dir"] and tools["edgrn2"] and tools["edcmp2"]),
        "GBIS + MATLAB okada85 + EDGRN/EDCMP",
        "commercial_runtime",
        [x for x, ok in [("Python okada_wrapper [OSS Fortran DC3D]", py_pkgs["okada_wrapper"]), ("Pyrocko/Fomosto PSGRN-PSCMP [OSS]", py_pkgs["pyrocko"]), ("Pure NumPy/SciPy Okada85 [OSS]", py_pkgs["scipy"])] if ok],
        ["Python okada_wrapper (open-source drop-in replacing MATLAB GBIS/okada85 to 1.7e-9)", "EDGRN/EDCMP (OSS Fortran) or Pyrocko PSGRN/PSCMP"],
    )
    register(
        "point_source_mt",
        bool(tools["gcap"] and tools["tel4"] and tools["fk_cap"]),
        "gCAPjoint1.0 + fk + tel4 (open-source)",
        "open-source",
        [x for x, ok in [("MTUQ [OSS Python CAP]", py_pkgs["mtuq"]), ("Pyrocko/Grond [OSS]", py_pkgs["pyrocko"])] if ok],
        ["gCAPjoint1.0 + fk", "MTUQ (OSS Python CAP)", "Pyrocko/Grond"],
    )
    register(
        "hypocenter_relocation",
        bool(tools["nlloc"]),
        f"NonLinLoc (Linux x86_64 OSS, abi={nlloc_abi})",
        "open-source",
        [x for x, ok in [("HYPOINVERSE hyp1.40 [OSS]", bool(tools["hyp140"])), ("ObsPy/SciPy 1D grid search [OSS]", py_pkgs["obspy"] and py_pkgs["scipy"])] if ok],
        ["Compile NonLinLoc from source if GLIBC mismatch", "HYPOINVERSE / HypoDD (LOC-FLOW)", "ObsPy/SciPy 1D grid search"],
    )
    register(
        "first_motion_mechanism",
        bool(tools["skhash_bin"]),
        "SKHASH v1.1.4 (Fortran OSS)",
        "open-source",
        [x for x, ok in [("SKHASH pure-Python [OSS]", bool(skhash_py)), ("ObsPy polarity grid check [OSS]", py_pkgs["obspy"])] if ok],
        ["USGS SKHASH (isolated numpy<2 conda env)", "HASH / FOCMEC (OSS Fortran)"],
    )
    register(
        "p_wave_picking",
        bool(tools["pose_dir"] or tools["eqt_dir"]),
        "POSE / EQTransformer + 2-12 Hz AIC (open-source)",
        "open-source",
        [x for x, ok in [("SeisBench PhaseNet/EQT [OSS]", py_pkgs["seisbench"]), ("ObsPy 2-12 Hz threshold + Maeda AIC [OSS]", py_pkgs["obspy"])] if ok],
        ["SeisBench (`pip install seisbench`)", "Pure-Python 2-12 Hz amplitude threshold + AIC"],
    )
    register(
        "shallow_rayleigh_vs",
        bool(py_pkgs["scipy"] and tools["fk_cap"] and tools["syn_cap"]),
        "Bundled Fast Delta Matrix + MFT + fk/syn (open-source)",
        "open-source",
        [x for x, ok in [("CPS surf96/sdisp96 [OSS]", bool(tools["surf96"])), ("Python disba [OSS]", py_pkgs["disba"]), ("Bundled Fast Delta Matrix dispersion-only [OSS]", py_pkgs["scipy"])] if ok],
        ["Compile fk/syn for Phase 5 full-waveform closure", "CPS (surf96) or Python disba"],
    )
    register(
        "plotting_and_publishing",
        bool(tools["gmt"] and py_pkgs["reportlab"]),
        "GMT 6 / PyGMT + Matplotlib + reportlab + python-docx (open-source)",
        "open-source",
        [x for x, ok in [("Headless Chromium / wkhtmltopdf [OSS]", bool(tools["chromium"])), ("Pandoc [OSS]", bool(tools["pandoc"])), ("HTML + Matplotlib [OSS]", py_pkgs["scipy"])] if ok],
        ["Install reportlab + python-docx (OSS; avoid weasyprint under Conda libpango ABI conflict)"],
    )

    return {
        "schema_version": "2.2",
        "target_platform": "linux-x86_64",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "hardware": hw,
        "system_and_hpc": sys_deps,
        "conda_envs": conda_envs,
        "tools": tools,
        "python_packages": py_pkgs,
        "credentials": creds,
        "capabilities": capabilities,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="On-demand Linux x86_64 environment & open-source substitution probe.")
    parser.add_argument("--save-profile", action="store_true", help=f"Cache profile to {DEFAULT_PROFILE_PATH}")
    parser.add_argument("--profile-path", default=str(DEFAULT_PROFILE_PATH), help="Custom output JSON path")
    parser.add_argument("--workdir", default=".", help="Event working directory for disk-space audit")
    parser.add_argument("--search-roots", nargs="*", default=[], help="Extra Linux software root dirs to scan")
    parser.add_argument("--simulate-missing", default="", help="Comma-separated tool keys to simulate missing")
    args = parser.parse_args()

    sim_missing = {x.strip() for x in args.simulate_missing.split(",") if x.strip()}
    profile = probe_all(args.search_roots, sim_missing, Path(args.workdir))
    hw = profile["hardware"]
    sd = profile["system_and_hpc"]

    print(f"=== Quake Source Studio Linux x86_64 Audit ({hw['hostname']}) ===")
    if not hw["is_linux_x86_64"]:
        print(f"[WARN] Non-Linux-x86_64 host detected: {hw['os']}. This plugin targets Linux x86_64.")
    print(f"OS: {hw['os']} | CPU: {hw['cpu_count']} | RAM: {hw['ram_gb']} GB")
    print(f"Disk free -> Home: {hw['home_disk_free_gb']} GB | Workdir ({hw['workdir_checked']}): {hw['workdir_disk_free_gb']} GB")
    if hw["prefer_cloud_sar_due_to_disk"]:
        print("[WARN] Workdir disk < 100 GB: prefer cloud NASA NISAR L2 GUNW / ASF HyP3 over local raw RSLC/SLC.")
    print(f"HPC/Build -> modules={sd['has_env_modules']} slurm={sd['has_slurm']} csh={sd['has_csh_tcsh']} gfortran={sd['has_gfortran']} proxy={sd['http_proxy_set']}")
    print(f"Safe worker caps -> MATLAB: <= {hw['recommended_matlab_workers']} | Python: <= {hw['recommended_python_workers']}")
    print("\nCapabilities & Open-Source Substitution Plan:")
    for name, cap in profile["capabilities"].items():
        tag = {"OPTIMAL": "OPT ", "OSS_FALLBACK_READY": "OSS ", "MISSING_INSTALL_OSS": "MISS"}[cap["status"]]
        lic = "[COMM]" if "commercial" in cap["primary_license"] else "[OSS ]"
        extra = "" if cap["status"] == "OPTIMAL" else f" | OSS alt: {cap['recommended_open_source_substitutes'][0]}"
        print(f"  [{tag}] {lic} {name:28s} -> {cap['active_backend']}{extra}")

    if args.save_profile and not sim_missing:
        out = Path(args.profile_path).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\n[OK] Saved cached machine profile -> {out}")


if __name__ == "__main__":
    main()
