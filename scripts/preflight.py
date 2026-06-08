#!/usr/bin/env python3
"""Check native prerequisites without importing project dependencies."""

from __future__ import annotations

import ctypes.util
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


def command_version(command: str, args: list[str]) -> tuple[bool, str]:
    path = shutil.which(command)
    if not path:
        return False, "not found"
    result = subprocess.run(
        [path, *args],
        capture_output=True,
        text=True,
        check=False,
    )
    output = (result.stdout or result.stderr).strip().splitlines()
    detail = output[-1] if output else f"exit {result.returncode}"
    return result.returncode == 0, f"{path} ({detail})"


def executable_version(path: str, args: list[str]) -> tuple[bool, str, str]:
    if not Path(path).is_file():
        return False, f"{path} (not found)", ""
    result = subprocess.run(
        [path, *args],
        capture_output=True,
        text=True,
        check=False,
    )
    output = (result.stdout or result.stderr).strip()
    detail = output.splitlines()[-1] if output else f"exit {result.returncode}"
    return result.returncode == 0, f"{path} ({detail})", output


def gpu_compute_capability() -> tuple[bool, str]:
    path = shutil.which("nvidia-smi")
    if not path:
        return False, ""
    result = subprocess.run(
        [path, "--query-gpu=compute_cap", "--format=csv,noheader"],
        capture_output=True,
        text=True,
        check=False,
    )
    value = result.stdout.strip().splitlines()[0] if result.stdout.strip() else ""
    return result.returncode == 0 and bool(value), value


def main() -> int:
    checks: list[tuple[str, bool, str]] = []
    checks.append(
        (
            "Python",
            sys.version_info >= (3, 10),
            platform.python_version(),
        )
    )
    checks.append(("Linux", platform.system() == "Linux", platform.platform()))

    for name, args in (
        ("git", ["--version"]),
        ("cmake", ["--version"]),
        ("nvidia-smi", ["--query-gpu=name,driver_version", "--format=csv,noheader"]),
    ):
        ok, detail = command_version(name, args)
        checks.append((name, ok, detail))

    nvcc = os.environ.get("CUDACXX") or shutil.which("nvcc") or ""
    nvcc_ok, nvcc_detail, nvcc_output = executable_version(nvcc, ["--version"])
    checks.append(("nvcc", nvcc_ok, nvcc_detail))

    capability_ok, capability = gpu_compute_capability()
    checks.append(("GPU compute capability", capability_ok, capability or "unknown"))

    compatibility_ok = nvcc_ok and capability_ok
    compatibility_detail = "unable to determine"
    version_match = re.search(r"release\s+(\d+)\.(\d+)", nvcc_output)
    if version_match and capability_ok:
        toolkit = tuple(map(int, version_match.groups()))
        gpu_major = int(capability.split(".", 1)[0])
        compatibility_ok = gpu_major < 12 or toolkit >= (12, 8)
        compatibility_detail = f"CUDA {toolkit[0]}.{toolkit[1]} for compute {capability}"
    checks.append(("CUDA compatibility", compatibility_ok, compatibility_detail))

    portaudio = ctypes.util.find_library("portaudio")
    checks.append(("PortAudio", portaudio is not None, portaudio or "not found"))

    jobs = os.environ.get("VOICE_TO_CLAUDE_BUILD_JOBS", "2")
    jobs_ok = jobs.isdigit() and int(jobs) > 0
    checks.append(("Build jobs", jobs_ok, jobs))

    for name, ok, detail in checks:
        print(f"[{'OK' if ok else 'FAIL'}] {name}: {detail}")

    if os.environ.get("CUDACXX"):
        print(f"[INFO] CUDACXX: {os.environ['CUDACXX']}")
    if os.environ.get("CUDAHOSTCXX"):
        print(f"[INFO] CUDAHOSTCXX: {os.environ['CUDAHOSTCXX']}")

    return 0 if all(ok for _, ok, _ in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
