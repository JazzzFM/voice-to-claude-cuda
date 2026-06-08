from pathlib import Path

from voice_to_claude.config import Config
from voice_to_claude.transcriber import Transcriber


def test_transcribe_invokes_whisper_cli(tmp_path, monkeypatch):
    whisper_cli = tmp_path / "whisper-cli"
    whisper_cli.touch()
    models = tmp_path / "models"
    models.mkdir()
    (models / "ggml-base.bin").touch()
    audio = tmp_path / "audio.wav"
    audio.touch()

    config = Config(
        whisper_cpp_path=str(whisper_cli),
        models_dir=str(models),
        model="base",
    )

    def fake_run(command, **_kwargs):
        assert command[0] == str(whisper_cli)
        assert Path(command[command.index("-f") + 1]) == audio
        return type(
            "Result",
            (),
            {"returncode": 0, "stdout": " hello   world \n", "stderr": ""},
        )()

    monkeypatch.setattr("voice_to_claude.transcriber.subprocess.run", fake_run)

    result = Transcriber(config).transcribe(audio)

    assert result.success is True
    assert result.text == "hello world"
