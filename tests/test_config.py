from voice_to_claude import config


def test_config_round_trip(tmp_path, monkeypatch):
    config_file = tmp_path / "config.json"
    monkeypatch.setattr(config, "DEFAULT_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config, "DEFAULT_CONFIG_FILE", config_file)

    original = config.Config(
        model="tiny",
        backend="cuda",
        output_mode="clipboard",
        setup_complete=True,
    )
    original.save()

    loaded = config.Config.load()

    assert loaded.model == "tiny"
    assert loaded.backend == "cuda"
    assert loaded.output_mode == "clipboard"
    assert loaded.setup_complete is True


def test_hotkey_description():
    value = config.Config(
        hotkey_ctrl=True,
        hotkey_alt=False,
        hotkey_shift=True,
    )

    assert value.get_hotkey_description() == "Ctrl+Shift"
