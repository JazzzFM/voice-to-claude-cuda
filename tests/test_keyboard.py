from voice_to_claude import keyboard


def test_copy_to_clipboard_uses_wayland(monkeypatch):
    calls = []

    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.setattr(keyboard.platform, "system", lambda: "Linux")
    monkeypatch.setattr(keyboard.shutil, "which", lambda name: f"/usr/bin/{name}")

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return type("Result", (), {"returncode": 0})()

    monkeypatch.setattr(keyboard.subprocess, "run", fake_run)

    assert keyboard.TextInjector.copy_to_clipboard("hello") is True
    assert calls[0][0] == ["wl-copy"]
    assert calls[0][1]["input"] == "hello"


def test_copy_to_clipboard_returns_false_without_tool(monkeypatch):
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setattr(keyboard.platform, "system", lambda: "Linux")
    monkeypatch.setattr(keyboard.shutil, "which", lambda _name: None)

    assert keyboard.TextInjector.copy_to_clipboard("hello") is False
