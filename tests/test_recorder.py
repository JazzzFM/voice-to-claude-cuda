import wave

import numpy as np

from voice_to_claude.recorder import AudioRecorder


def test_save_to_wav(tmp_path):
    recorder = AudioRecorder(sample_rate=16_000)
    path = tmp_path / "sample.wav"
    audio = np.zeros((16_000, 1), dtype=np.float32)

    recorder.save_to_wav(audio, path)

    with wave.open(str(path), "rb") as wav:
        assert wav.getframerate() == 16_000
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getnframes() == 16_000
