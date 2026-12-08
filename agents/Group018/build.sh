#!/usr/bin/env bash
# Builds Group 18's compiled search core (search/csrc/hexcore.c) as
# agents/Group018/search/libhexcore.so. Run from the repository root:
#     bash agents/Group018/build.sh
# The marking machine is x86-64, so build in the hex-build Docker image
# (see docs/SEARCH-LOG.md). On a Mac, LOCAL=1 builds libhexcore.local.so
# for local testing only (git-ignored, never submitted).
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$DIR/search/csrc/hexcore.c"
OUT="$DIR/search/libhexcore.so"
FLAGS=(-O3 -shared -fPIC -pthread -Wall)
if [[ "${LOCAL:-0}" == "1" ]]; then
    OUT="$DIR/search/libhexcore.local.so"
else
    FLAGS+=(-march=x86-64-v3)
fi
if command -v gcc >/dev/null 2>&1; then
    gcc -std=gnu99 "${FLAGS[@]}" "$SRC" -o "$OUT" -lm
else
    g++ -x c++ "${FLAGS[@]}" "$SRC" -o "$OUT" -lm
fi
echo "built $OUT"
