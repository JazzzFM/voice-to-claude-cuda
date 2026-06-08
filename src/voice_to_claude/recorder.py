"""Audio recording functionality."""

import os
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

from .config import SAMPLE_RATE


def _sounddevice():
    """Import sounddevice lazily so status/config work without PortAudio."""
    import sounddevice

    return sounddevice


class AudioRecorder:
    """Records audio from the default microphone."""

    def __init__(self, sample_rate: int = SAMPLE_RATE, max_seconds: int = 60):
        self.sample_rate = sample_rate
        self.max_seconds = max_seconds
        self.is_recording = False
        self.audio_data: list[np.ndarray] = []
        self.stream: Any | None = None

    def _audio_callback(self, indata: np.ndarray, frames: int, time_info, status) -> None:
        """Callback for audio stream."""
        if self.is_recording:
            self.audio_data.append(indata.copy())

    def start(self) -> bool:
        """Start recording audio. Returns True if successful."""
        if self.is_recording:
            return False

        self.is_recording = True
        self.audio_data = []

        try:
            sd = _sounddevice()
            self.stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype=np.float32,
                callback=self._audio_callback,
            )
            self.stream.start()
            return True
        except Exception as e:
            self.is_recording = False
            raise MicrophoneError(
                f"Microphone error: {e}\n\n"
                "Check that libportaudio is installed and that the terminal "
                "can access the default microphone."
            ) from e

    def stop(self) -> np.ndarray | None:
        """Stop recording and return audio data. Returns None if no audio."""
        if not self.is_recording:
            return None

        self.is_recording = False

        # Stop and close stream
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

        # Return concatenated audio
        if not self.audio_data:
            return None

        return np.concatenate(self.audio_data)

    def save_to_wav(self, audio: np.ndarray, path: Path | None = None) -> Path:
        """Save audio data to a WAV file. Returns the path."""
        if path is None:
            fd, temp_path = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            path = Path(temp_path)

        audio_int16 = (audio * 32767).astype(np.int16)
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(self.sample_rate)
            wav.writeframes(audio_int16.tobytes())
        return path

    def get_duration(self, audio: np.ndarray) -> float:
        """Get duration of audio in seconds."""
        return len(audio) / self.sample_rate

    @staticmethod
    def check_microphone() -> bool:
        """Check if microphone is available."""
        try:
            default_input = _sounddevice().query_devices(kind="input")
            return default_input is not None
        except Exception:
            return False


class RecordingError(Exception):
    """Error during recording."""

    pass


class MicrophoneError(RecordingError):
    """Microphone permission or hardware error."""

    pass
