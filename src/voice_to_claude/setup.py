"""
Main setup module for voice-to-claude-cuda.
Builds whisper.cpp, downloads model, configures daemon.
"""

import argparse
import ctypes.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


def _get_plugin_root() -> Path:
    env_root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if env_root:
        return Path(env_root).expanduser()
    # If running as module, go up from src/voice_to_claude
    return Path(__file__).resolve().parents[2]


WHISPER_REPOSITORY = "https://github.com/ggml-org/whisper.cpp.git"
WHISPER_REVISION = os.environ.get(
    "VOICE_TO_CLAUDE_WHISPER_REV",
    "84bd03a438454a82150853dce83818013c6609d2",
)

HOME = Path.home()
INSTALL_DIR = Path(
    os.environ.get(
        "VOICE_TO_CLAUDE_DATA_DIR",
        HOME / ".local" / "share" / "voice-to-claude-cuda",
    )
).expanduser()
CONFIG_DIR = Path(
    os.environ.get(
        "VOICE_TO_CLAUDE_CONFIG_DIR",
        HOME / ".config" / "voice-to-claude-cuda",
    )
).expanduser()
CONFIG_FILE = CONFIG_DIR / "config.json"
WHISPER_DIR = INSTALL_DIR / "whisper.cpp"
BUILD_MARKER = WHISPER_DIR / "build" / ".voice-to-claude-cuda-backend"
PLUGIN_ROOT = _get_plugin_root()


def print_header(text):
    print(f"\n{'=' * 50}")
    print(text)
    print("=" * 50)


def print_step(num, total, text):
    print(f"\n[{num}/{total}] {text}")


def run_command(cmd, cwd=None, capture=False):
    """Run a command."""
    try:
        if capture:
            result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
            return result.returncode == 0, result.stdout, result.stderr
        else:
            result = subprocess.run(cmd, cwd=cwd)
            return result.returncode == 0, "", ""
    except Exception as e:
        return False, "", str(e)


def select_backend(requested="auto"):
    """Select whisper.cpp backend."""
    requested = (requested or "auto").lower()
    if requested in {"cuda", "metal", "cpu"}:
        return requested
    if platform.system() == "Darwin":
        return "metal"
    if platform.system() == "Linux" and (shutil.which("nvcc") or shutil.which("nvidia-smi")):
        return "cuda"
    return "cpu"


def check_cuda_runtime():
    """Return whether the NVIDIA runtime is available."""
    if os.environ.get("VOICE_TO_CLAUDE_ALLOW_BROKEN_CUDA") == "1":
        print("  Warning: skipping CUDA runtime check because VOICE_TO_CLAUDE_ALLOW_BROKEN_CUDA=1.")
        return True
    if not shutil.which("nvidia-smi"):
        print(
            "  Error: nvidia-smi was not found. Install/enable the NVIDIA driver before CUDA setup."
        )
        return False
    success, _, err = run_command(["nvidia-smi"], capture=True)
    if not success:
        print("  Error: nvidia-smi failed. Fix the NVIDIA driver before CUDA setup.")
        if err.strip():
            print(f"  nvidia-smi: {err.strip().splitlines()[-1]}")
        return False
    return True


def check_cuda_toolchain():
    """Reject CUDA toolkits that cannot compile for the detected GPU."""
    compiler = os.environ.get("CUDACXX") or shutil.which("nvcc")
    if not compiler or not Path(compiler).is_file():
        print("  Error: CUDA compiler not found. Set CUDACXX or add nvcc to PATH.")
        return False

    success, stdout, stderr = run_command([compiler, "--version"], capture=True)
    version_match = re.search(r"release\s+(\d+)\.(\d+)", f"{stdout}\n{stderr}")
    if not success or not version_match:
        print(f"  Error: could not determine CUDA toolkit version from {compiler}.")
        return False

    success, stdout, _ = run_command(
        ["nvidia-smi", "--query-gpu=compute_cap", "--format=csv,noheader"],
        capture=True,
    )
    if not success or not stdout.strip():
        print("  Error: could not determine GPU compute capability.")
        return False

    toolkit = tuple(map(int, version_match.groups()))
    capability = stdout.strip().splitlines()[0]
    gpu_major = int(capability.split(".", 1)[0])
    if gpu_major >= 12 and toolkit < (12, 8):
        print(
            f"  Error: CUDA {toolkit[0]}.{toolkit[1]} cannot compile for "
            f"compute capability {capability}. Use CUDA 12.8 or newer."
        )
        return False
    return True


def check_prerequisites(backend):
    """Check required native tools and libraries before setup."""
    missing = []
    for command in ("git", "cmake"):
        if not shutil.which(command):
            missing.append(command)

    if ctypes.util.find_library("portaudio") is None:
        missing.append("libportaudio2")

    if backend == "cuda" and not (shutil.which("nvcc") or os.environ.get("CUDACXX")):
        missing.append("CUDA toolkit (nvcc)")

    if missing:
        print(f"  Error: missing prerequisites: {', '.join(missing)}")
        if platform.system() == "Linux":
            print("  On Ubuntu/Debian, run: ./scripts/install-system-deps.sh")
        return False
    return backend != "cuda" or check_cuda_toolchain()


def cmake_args_for_backend(backend):
    """Build cmake args for the selected backend."""
    args = ["cmake", "-B", "build"]
    if backend == "cuda":
        args.append("-DGGML_CUDA=ON")
        archs = os.environ.get("VOICE_TO_CLAUDE_CUDA_ARCHS")
        if archs:
            args.append(f"-DCMAKE_CUDA_ARCHITECTURES={archs}")
    elif backend == "metal":
        args.append("-DGGML_METAL=ON")
    return args


def check_whisper_built(backend=None):
    """Check if whisper.cpp is built."""
    whisper_cli = WHISPER_DIR / "build" / "bin" / "whisper-cli"
    if not whisper_cli.exists():
        return False
    if backend and BUILD_MARKER.exists():
        marker = BUILD_MARKER.read_text().strip()
        return marker == f"{backend}:{WHISPER_REVISION}"
    return backend is None


def checkout_whisper():
    """Clone whisper.cpp and check out the pinned, tested revision."""
    INSTALL_DIR.mkdir(parents=True, exist_ok=True)

    if not WHISPER_DIR.exists():
        print("  Cloning whisper.cpp...")
        success, _, err = run_command(
            ["git", "clone", "--filter=blob:none", WHISPER_REPOSITORY, str(WHISPER_DIR)],
            cwd=INSTALL_DIR,
        )
        if not success:
            print(f"  Error cloning whisper.cpp: {err}")
            return False

    success, _, err = run_command(
        ["git", "checkout", "--detach", WHISPER_REVISION],
        cwd=WHISPER_DIR,
        capture=True,
    )
    if not success:
        print(f"  Error checking out whisper.cpp revision {WHISPER_REVISION}: {err.strip()}")
        return False
    return True


def build_whisper(backend):
    """Clone and build whisper.cpp with the selected backend."""
    if not check_prerequisites(backend):
        return False
    if backend == "cuda" and not check_cuda_runtime():
        return False

    print("  Creating install directory...")
    if not checkout_whisper():
        return False

    print(f"  Building with {backend.upper()} backend (this may take a few minutes)...")
    success, _, err = run_command(cmake_args_for_backend(backend), cwd=WHISPER_DIR)
    if not success:
        print(f"  Error running cmake: {err}")
        return False

    build_jobs = os.environ.get("VOICE_TO_CLAUDE_BUILD_JOBS", "2")
    if not build_jobs.isdigit() or int(build_jobs) < 1:
        print("  Error: VOICE_TO_CLAUDE_BUILD_JOBS must be a positive integer.")
        return False

    print(f"  Compiling with {build_jobs} parallel jobs...")
    success, _, err = run_command(["cmake", "--build", "build", f"-j{build_jobs}"], cwd=WHISPER_DIR)
    if not success:
        print(f"  Error building: {err}")
        return False

    if check_whisper_built():
        BUILD_MARKER.write_text(f"{backend}:{WHISPER_REVISION}\n")
        print("  ✓ whisper.cpp built successfully")
        return True
    else:
        print("  ✗ Build failed - whisper-cli not found")
        return False


def check_model_exists(model="base"):
    """Check if a model is downloaded."""
    model_file = WHISPER_DIR / "models" / f"ggml-{model}.bin"
    return model_file.exists()


def download_model(model="base"):
    """Download a Whisper model."""
    print(f"  Downloading {model} model...")
    success, _, err = run_command(["./models/download-ggml-model.sh", model], cwd=WHISPER_DIR)
    if success and check_model_exists(model):
        print(f"  ✓ {model} model downloaded")
        return True
    else:
        print(f"  ✗ Failed to download model: {err}")
        return False


def save_config(backend):
    """Save configuration file."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    config = {
        "whisper_cpp_path": str(WHISPER_DIR / "build" / "bin" / "whisper-cli"),
        "models_dir": str(WHISPER_DIR / "models"),
        "model": "base",
        "backend": backend,
        "hotkey_ctrl": True,
        "hotkey_alt": True,
        "hotkey_shift": False,
        "hotkey_cmd": False,
        "output_mode": "keyboard",
        "sound_effects": True,
        "max_recording_seconds": 60,
        "setup_complete": True,
    }

    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)

    print("  ✓ Configuration saved")
    return True


def run_setup(skip_build=False, skip_model=False, backend="auto"):
    """Run the full setup process."""
    print_header("voice-to-claude-cuda Setup")
    selected_backend = select_backend(backend)
    if not check_prerequisites(selected_backend):
        sys.exit(1)

    total_steps = 2
    if not skip_build:
        total_steps += 1
    if not skip_model:
        total_steps += 1

    current_step = 0

    # Step 1: Build whisper.cpp
    if not skip_build:
        current_step += 1
        print_step(current_step, total_steps, "Setting up whisper.cpp...")

        if check_whisper_built(selected_backend):
            print(f"  ✓ whisper.cpp already built with {selected_backend.upper()} backend")
        else:
            if not build_whisper(selected_backend):
                print("\n  ✗ Failed to build whisper.cpp")
                print("  Make sure cmake and the selected GPU toolchain are installed.")
                print("  Linux/NVIDIA CUDA build:")
                print("    cmake -B build -DGGML_CUDA=ON")
                print("    cmake --build build -j2")
                sys.exit(1)

    # Step 2: Download model
    if not skip_model:
        current_step += 1
        print_step(current_step, total_steps, "Downloading Whisper model...")

        if check_model_exists("base"):
            print("  ✓ Base model already downloaded")
        else:
            if not download_model("base"):
                print("\n  ✗ Failed to download model")
                print("  Try manually:")
                print(f"    cd {WHISPER_DIR}")
                print("    ./models/download-ggml-model.sh base")
                sys.exit(1)

    # Step 3: Save configuration
    current_step += 1
    print_step(current_step, total_steps, "Saving configuration...")

    save_config(selected_backend)

    # Done!
    print_header("Setup Complete!")
    print("""
To start voice dictation:
  /voice-to-claude-cuda:start

Then hold Ctrl+Alt and speak!
""")


def main():
    parser = argparse.ArgumentParser(description="voice-to-claude-cuda setup")
    parser.add_argument("--skip-build", action="store_true", help="Skip whisper.cpp build")
    parser.add_argument("--skip-model", action="store_true", help="Skip model download")
    parser.add_argument(
        "--backend",
        choices=["auto", "cuda", "metal", "cpu"],
        default="auto",
        help="whisper.cpp backend",
    )
    args = parser.parse_args()

    run_setup(skip_build=args.skip_build, skip_model=args.skip_model, backend=args.backend)


if __name__ == "__main__":
    main()
