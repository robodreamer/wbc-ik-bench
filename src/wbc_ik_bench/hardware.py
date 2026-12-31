"""Collect hardware and thread settings for the run manifest."""

from __future__ import annotations

import os
import platform
import sys
from pathlib import Path


def cpu_model() -> str:
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text().splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or platform.machine()


def ram_gb() -> float:
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        for line in meminfo.read_text().splitlines():
            if line.startswith("MemTotal:"):
                kb = float(line.split()[1])
                return round(kb / (1024.0 * 1024.0), 2)
    return 0.0


def thread_settings() -> dict[str, str | None]:
    keys = (
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
    )
    return {key: os.environ.get(key) for key in keys}


def cpu_governor() -> str | None:
    path = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
    if path.is_file():
        return path.read_text().strip()
    return None


def collect_hardware() -> dict:
    return {
        "cpu_model": cpu_model(),
        "cpu_count": os.cpu_count() or 0,
        "ram_gb": ram_gb(),
        "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "python": sys.version.split()[0],
        "cpu_governor": cpu_governor(),
        "gpu": None,
        "cuda": None,
        "driver": None,
    }
