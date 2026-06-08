#!/usr/bin/env bash
set -euo pipefail

if ! command -v apt-get >/dev/null 2>&1; then
  echo "This helper supports Ubuntu/Debian only." >&2
  echo "Install Git, CMake, a C/C++ compiler, PortAudio, and a clipboard tool." >&2
  exit 1
fi

packages=(
  build-essential
  cmake
  git
  libportaudio2
  pulseaudio-utils
  python3
  python3-venv
  wl-clipboard
  xclip
)

if apt-cache show gcc-13 >/dev/null 2>&1 && apt-cache show g++-13 >/dev/null 2>&1; then
  packages+=(gcc-13 g++-13)
fi

sudo apt-get update
sudo apt-get install -y "${packages[@]}"

echo
echo "System dependencies installed."
if ! command -v nvcc >/dev/null 2>&1; then
  echo "CUDA nvcc is still missing. Install a supported NVIDIA CUDA toolkit."
fi
