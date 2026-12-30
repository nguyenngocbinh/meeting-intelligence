#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="$ROOT/.build/tinyasr"
MODELS="$ROOT/models"
COMMIT="c2e03f26442ab2e4b9e14c3919a85eede2f86d84"
UPSTREAM="https://github.com/dkaraush/tinyasr.git"

command -v cargo >/dev/null || { echo "Install Rust/Cargo 1.89+ first." >&2; exit 1; }
rustc --version
if [[ ! -d "$BUILD/.git" ]]; then
  mkdir -p "$(dirname "$BUILD")"
  git clone --filter=blob:none --no-checkout "$UPSTREAM" "$BUILD"
fi
git -C "$BUILD" sparse-checkout init --cone
git -C "$BUILD" sparse-checkout set src include
git -C "$BUILD" fetch origin "$COMMIT"
git -C "$BUILD" checkout --detach "$COMMIT"
python3 - "$BUILD/Cargo.toml" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
old = 'crate-type = ["rlib", "staticlib"]'
new = 'crate-type = ["rlib", "staticlib", "cdylib"]'
if old not in text and new not in text:
    raise SystemExit("Unexpected upstream Cargo.toml; inspect crate-type before building.")
path.write_text(text.replace(old, new), encoding="utf-8")
PY
cargo build --manifest-path "$BUILD/Cargo.toml" --release --features c-api

mkdir -p "$MODELS"
BASE="https://raw.githubusercontent.com/dkaraush/tinyasr/$COMMIT/models"
for name in vi.tzf silero_vad.onnx; do
  if [[ ! -f "$MODELS/$name" ]]; then
    curl --fail --location --retry 3 "$BASE/$name.gz" -o "$MODELS/$name.gz"
    gzip -dc "$MODELS/$name.gz" > "$MODELS/$name"
    rm "$MODELS/$name.gz"
  fi
done

LIB="$BUILD/target/release/libtinyasr.so"
[[ -f "$LIB" ]] || { echo "Expected shared library not found: $LIB" >&2; exit 1; }
printf 'TINYASR_LIBRARY_PATH=%s\n' "$LIB"
printf 'TINYASR_MODEL_PATH=%s\n' "$MODELS/vi.tzf"
printf 'TINYASR_VAD_PATH=%s\n' "$MODELS/silero_vad.onnx"
echo "Set ASR_BACKEND=tinyasr and copy these paths into .env."
