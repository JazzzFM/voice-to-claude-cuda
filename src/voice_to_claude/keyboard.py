"""Text injection functionality for Claude Code."""

import os
import platform
import shutil
import subprocess
import time


def _keyboard_api():
    """Import pynput lazily so non-GUI commands work over SSH/headless shells."""
    from pynput.keyboard import Controller, Key

    return Controller, Key


class TextInjector:
    """Injects text into Claude Code's input."""

    def __init__(self, mode: str = "keyboard"):
        """
        Initialize text injector.

        Args:
            mode: "keyboard" for typing simulation, "clipboard" for paste
        """
        self.mode = mode
        controller, self.key = _keyboard_api()
        self.keyboard = controller()

    def inject(self, text: str) -> bool:
        """
        Inject text into the active input.

        Args:
            text: Text to inject

        Returns:
            True if successful
        """
        if not text:
            return False

        if self.mode == "keyboard":
            return self._inject_keyboard(text)
        else:
            return self._inject_clipboard(text)

    def _inject_keyboard(self, text: str) -> bool:
        """Type text character by character."""
        try:
            # Small delay to ensure focus
            time.sleep(0.05)

            # Type the text
            self.keyboard.type(text)
            return True
        except Exception as e:
            # Fall back to clipboard
            print(f"Keyboard typing failed, falling back to clipboard: {e}")
            return self._inject_clipboard(text)

    def _inject_clipboard(self, text: str) -> bool:
        """Copy text to clipboard and paste."""
        if not self.copy_to_clipboard(text):
            return False
        time.sleep(0.05)
        modifier = self.key.cmd if platform.system() == "Darwin" else self.key.ctrl
        self.keyboard.press(modifier)
        self.keyboard.press("v")
        self.keyboard.release("v")
        self.keyboard.release(modifier)
        return True

    @staticmethod
    def copy_to_clipboard(text: str) -> bool:
        """Just copy text to clipboard without pasting."""
        command = None
        if platform.system() == "Darwin" and shutil.which("pbcopy"):
            command = ["pbcopy"]
        elif os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
            command = ["wl-copy"]
        elif shutil.which("xclip"):
            command = ["xclip", "-selection", "clipboard"]
        elif shutil.which("xsel"):
            command = ["xsel", "--clipboard", "--input"]

        if command is None:
            return False

        try:
            result = subprocess.run(
                command,
                input=text,
                text=True,
                capture_output=True,
                check=False,
            )
            return result.returncode == 0
        except OSError:
            return False
