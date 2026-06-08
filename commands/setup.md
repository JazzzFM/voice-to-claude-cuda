---
description: Set up voice-to-claude-cuda - install dependencies, build whisper.cpp, download model
---

# voice-to-claude-cuda Setup

Run the setup preflight and then the setup script.

## Instructions

Run the preflight first so native dependency failures are reported clearly:

```bash
PYTHON_CMD="$(command -v python3.11 || command -v python3.12 || command -v python3.13 || command -v python3.14 || command -v python3)"; "$PYTHON_CMD" "${CLAUDE_PLUGIN_ROOT}/scripts/preflight.py" && "$PYTHON_CMD" "${CLAUDE_PLUGIN_ROOT}/scripts/setup.py" --backend cuda
```

The script will:
- Require Python 3.10+
- Create a local `.venv` in the plugin directory
- Install dependencies in the venv (isolated)
- Build a pinned whisper.cpp revision with CUDA support on Linux/NVIDIA
- Compile with two parallel jobs by default to avoid exhausting RAM
- Download the Whisper model (~142MB)
- Configure everything

Native dependencies can be installed on Ubuntu/Debian with:

```bash
${CLAUDE_PLUGIN_ROOT}/scripts/install-system-deps.sh
```

### Step 2: Handle Common Errors

**"Microphone permission denied":**
```
Your desktop session may require microphone permission for audio recording.

1. Check your OS audio/privacy settings
2. Confirm the terminal can access your microphone
3. Re-run: /voice-to-claude-cuda:setup
```

**"Keyboard injection not working":**
```
Keyboard injection may require desktop accessibility or input permissions.

1. Check your OS accessibility/input settings
2. Try clipboard output mode if keyboard injection is blocked
3. Re-run: /voice-to-claude-cuda:start
```

**cmake or build errors:**
```bash
# Ensure CUDA and cmake are installed

# Try rebuilding
cd ~/.local/share/voice-to-claude-cuda/whisper.cpp
cmake -B build -DGGML_CUDA=ON
cmake --build build -j2
```

**CUDA runtime errors:**
```bash
nvidia-smi
```

### Success

When setup completes successfully, you'll see:
```
Setup Complete!
To start voice dictation:
  /voice-to-claude-cuda:start

Then hold Ctrl+Alt and speak!
```

Use `/voice-to-claude-cuda:start` to start the daemon.
