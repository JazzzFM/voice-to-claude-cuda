from voice_to_claude import setup


def test_cuda_cmake_args(monkeypatch):
    monkeypatch.setenv("VOICE_TO_CLAUDE_CUDA_ARCHS", "120")

    args = setup.cmake_args_for_backend("cuda")

    assert "-DGGML_CUDA=ON" in args
    assert "-DCMAKE_CUDA_ARCHITECTURES=120" in args


def test_requested_backend_wins():
    assert setup.select_backend("cuda") == "cuda"
    assert setup.select_backend("cpu") == "cpu"


def test_build_marker_includes_pinned_revision(tmp_path, monkeypatch):
    build_dir = tmp_path / "build"
    bin_dir = build_dir / "bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "whisper-cli").touch()
    marker = build_dir / ".voice-to-claude-cuda-backend"
    marker.write_text(f"cuda:{setup.WHISPER_REVISION}\n")

    monkeypatch.setattr(setup, "WHISPER_DIR", tmp_path)
    monkeypatch.setattr(setup, "BUILD_MARKER", marker)

    assert setup.check_whisper_built("cuda") is True
    assert setup.check_whisper_built("cpu") is False


def test_rejects_old_cuda_for_blackwell(tmp_path, monkeypatch):
    compiler = tmp_path / "nvcc"
    compiler.touch()
    monkeypatch.setenv("CUDACXX", str(compiler))

    def fake_run(command, **_kwargs):
        if command[0] == str(compiler):
            return True, "Cuda compilation tools, release 12.4, V12.4.131", ""
        return True, "12.0\n", ""

    monkeypatch.setattr(setup, "run_command", fake_run)

    assert setup.check_cuda_toolchain() is False


def test_accepts_cuda_13_for_blackwell(tmp_path, monkeypatch):
    compiler = tmp_path / "nvcc"
    compiler.touch()
    monkeypatch.setenv("CUDACXX", str(compiler))

    def fake_run(command, **_kwargs):
        if command[0] == str(compiler):
            return True, "Cuda compilation tools, release 13.1, V13.1.115", ""
        return True, "12.0\n", ""

    monkeypatch.setattr(setup, "run_command", fake_run)

    assert setup.check_cuda_toolchain() is True
