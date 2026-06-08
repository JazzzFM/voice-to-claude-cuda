"""Audio feedback sounds."""

import platform
import shutil
import subprocess
from pathlib import Path

LINUX_SOUNDS = {
    "start": "/usr/share/sounds/freedesktop/stereo/message.oga",
    "stop": "/usr/share/sounds/freedesktop/stereo/complete.oga",
    "success": "/usr/share/sounds/freedesktop/stereo/service-login.oga",
    "error": "/usr/share/sounds/freedesktop/stereo/dialog-error.oga",
}

MACOS_SOUNDS = {
    "start": "/System/Library/Sounds/Pop.aiff",
    "stop": "/System/Library/Sounds/Tink.aiff",
    "success": "/System/Library/Sounds/Glass.aiff",
    "error": "/System/Library/Sounds/Basso.aiff",
}


def _play(kind: str) -> None:
    if platform.system() == "Darwin" and shutil.which("afplay"):
        command = ["afplay", MACOS_SOUNDS[kind]]
    elif shutil.which("paplay") and Path(LINUX_SOUNDS[kind]).exists():
        command = ["paplay", LINUX_SOUNDS[kind]]
    elif shutil.which("canberra-gtk-play"):
        command = ["canberra-gtk-play", "--id", "dialog-information"]
    else:
        return
    subprocess.run(command, capture_output=True, check=False)


def play_start_sound() -> None:
    """Play sound when recording starts."""
    _play("start")


def play_stop_sound() -> None:
    """Play sound when recording stops."""
    _play("stop")


def play_success_sound() -> None:
    """Play sound on successful transcription."""
    _play("success")


def play_error_sound() -> None:
    """Play sound on error."""
    _play("error")
