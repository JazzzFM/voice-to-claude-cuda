#!/usr/bin/env bash
set -euo pipefail

cuda_root="${1:-/usr/local/cuda-13.1}"
header="${cuda_root}/targets/x86_64-linux/include/crt/math_functions.h"
backup="${header}.voice-to-claude-cuda.bak"

if [[ ! -f "${header}" ]]; then
  echo "CUDA header not found: ${header}" >&2
  exit 1
fi

if ! "${cuda_root}/bin/nvcc" --version | grep -q "release 13.1"; then
  echo "Refusing to patch: ${cuda_root} is not CUDA 13.1." >&2
  exit 1
fi

python3 - "${header}" "${backup}" <<'PY'
from pathlib import Path
import shutil
import sys

header = Path(sys.argv[1])
backup = Path(sys.argv[2])
source = header.read_text()

replacements = {
    "rsqrt(double x) __NV_IEC_60559_FUNCS_EXCEPTION_SPECIFIER;":
        "rsqrt(double x) __THROW;",
    "rsqrtf(float x) __NV_IEC_60559_FUNCS_EXCEPTION_SPECIFIER;":
        "rsqrtf(float x) __THROW;",
}

if all(new in source for new in replacements.values()):
    print("CUDA header is already patched.")
    raise SystemExit(0)

missing = [old for old in replacements if old not in source]
if missing:
    print("Refusing to patch: expected CUDA 13.1 declarations were not found.", file=sys.stderr)
    raise SystemExit(1)

if not backup.exists():
    shutil.copy2(header, backup)

for old, new in replacements.items():
    source = source.replace(old, new, 1)
header.write_text(source)
print(f"Patched {header}")
print(f"Backup: {backup}")
PY
