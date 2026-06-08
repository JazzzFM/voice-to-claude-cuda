#!/usr/bin/env python3
"""Run voice-to-claude-cuda directly from a Claude Code plugin checkout."""

import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT / "src"))

from voice_to_claude.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
