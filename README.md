# voice-to-claude-cuda

Offline voice dictation for Claude Code, accelerated by NVIDIA CUDA and
[`whisper.cpp`](https://github.com/ggml-org/whisper.cpp).

Hold `Ctrl+Alt`, speak, and release. The daemon records from the default
microphone, transcribes locally on the GPU, and types the result into the
focused Claude Code input.

## Features

- Local speech-to-text: audio is not sent to a cloud API.
- Native CUDA acceleration through `whisper.cpp`.
- Claude Code slash commands for setup, start, stop, status, and configuration.
- Configurable Whisper model, hotkey, output mode, and sound feedback.
- Linux clipboard support for Wayland and X11.
- Reproducible `whisper.cpp` build pinned to a tested commit.
- Conservative build parallelism (`-j2`) to prevent memory exhaustion.

## Tested Configuration

| Component | Tested value |
| --- | --- |
| OS | Ubuntu 26.04 LTS |
| GPU | NVIDIA GeForce RTX 5080 Laptop GPU |
| Driver | 595.71.05 |
| CUDA toolkit | 13.1 |
| GPU architecture | Blackwell, compute capability 12.0 |
| Python | 3.14 |
| whisper.cpp | `84bd03a438454a82150853dce83818013c6609d2` |

Other NVIDIA GPUs and recent Linux distributions should work when supported by
the installed CUDA toolkit.

## Requirements

- Linux with an NVIDIA GPU and a working `nvidia-smi`.
- CUDA toolkit with `nvcc`. RTX 50-series GPUs require a toolkit that supports
  compute capability 12.0.
- Python 3.10 or newer.
- Git, CMake, a supported C/C++ compiler, and PortAudio.
- A graphical desktop session that allows global keyboard and microphone access.

On Ubuntu or Debian:

```bash
./scripts/install-system-deps.sh
```

Install the CUDA toolkit from NVIDIA separately, then verify:

```bash
nvidia-smi
nvcc --version
python3 scripts/preflight.py
```

## Install In Claude Code

Add this repository as a marketplace and install the plugin:

```bash
claude plugin marketplace add JazzzFM/voice-to-claude-cuda
claude plugin install voice-to-claude-cuda@voice-to-claude-cuda-marketplace
```

Restart Claude Code, then run:

```text
/voice-to-claude-cuda:setup
/voice-to-claude-cuda:start
```

Hold `Ctrl+Alt` while speaking and release it to transcribe.

## CUDA Toolchain Selection

If several CUDA versions are installed, select one explicitly:

```bash
export PATH=/usr/local/cuda-13.1/bin:$PATH
export CUDAToolkit_ROOT=/usr/local/cuda-13.1
export CUDACXX=/usr/local/cuda-13.1/bin/nvcc
export CUDAHOSTCXX=/usr/bin/g++-13
export CC=/usr/bin/gcc-13
export CXX=/usr/bin/g++-13
```

The build defaults to two parallel compiler processes. Override only when the
machine has enough RAM:

```bash
export VOICE_TO_CLAUDE_BUILD_JOBS=4
```

## Commands

| Command | Purpose |
| --- | --- |
| `/voice-to-claude-cuda:setup` | Build `whisper.cpp`, download the base model, and save config |
| `/voice-to-claude-cuda:start` | Start the background daemon |
| `/voice-to-claude-cuda:stop` | Stop the daemon |
| `/voice-to-claude-cuda:status` | Show setup and daemon status |
| `/voice-to-claude-cuda:config` | Change model, hotkey, output, or sounds |

Runtime data is stored outside the repository:

- Build and models: `~/.local/share/voice-to-claude-cuda`
- Configuration and logs: `~/.config/voice-to-claude-cuda`

## Troubleshooting

### `PortAudio library not found`

```bash
sudo apt-get install libportaudio2
```

### Wrong CUDA version is selected

Check `which nvcc` and use the environment variables in
[CUDA Toolchain Selection](#cuda-toolchain-selection).

### CUDA 13.1 and recent glibc fail on `rsqrt`

Some CUDA 13.1 Linux packages contain exception specifications in
`crt/math_functions.h` that conflict with recent glibc headers. Confirm that
your error mentions `rsqrt`, `rsqrtf`, or
`__NV_IEC_60559_FUNCS_EXCEPTION_SPECIFIER`, then run:

```bash
sudo ./scripts/patch-cuda-13.1-glibc.sh /usr/local/cuda-13.1
```

The script verifies the expected declarations and creates a backup before
changing the vendor header. Do not use it for unrelated compiler errors.

### Clipboard mode does not work

Install `wl-clipboard` for Wayland or `xclip` for X11:

```bash
sudo apt-get install wl-clipboard xclip
```

## Development

```bash
uv sync --all-extras
uv run ruff check .
uv run pytest
claude plugin validate --strict .
```

The CUDA build revision can be overridden for development with
`VOICE_TO_CLAUDE_WHISPER_REV`, but releases keep a tested commit pinned.

## Credits

This project is a CUDA-focused fork of
[`enesbasbug/voice-to-claude`](https://github.com/enesbasbug/voice-to-claude),
which originated from VoiceToClipboard. Speech recognition is provided by
[`ggml-org/whisper.cpp`](https://github.com/ggml-org/whisper.cpp).

## License

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
