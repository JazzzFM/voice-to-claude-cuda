# Contributing

## Development setup

```bash
uv sync --all-extras
uv run ruff check .
uv run pytest
claude plugin validate --strict .
```

Do not commit models, CUDA build outputs, virtual environments, logs, or local
configuration. Keep the default build concurrency conservative because CUDA
template compilation can consume several gigabytes of RAM per process.

## Pull requests

- Explain the GPU, driver, CUDA toolkit, operating system, and Python version
  used for testing.
- Add or update tests for behavior changes.
- Keep Linux CPU and non-GUI status/config commands usable without CUDA,
  PortAudio, or a display server.
- Preserve upstream attribution and MIT license notices.
