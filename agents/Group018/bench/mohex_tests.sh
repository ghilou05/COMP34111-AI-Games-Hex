#!/usr/bin/env bash
# Head-to-head tests for the MoHex-style search (#38). Run inside the Docker
# container from the repo root, after: bash agents/Group018/build.sh
#     bash agents/Group018/bench/mohex_tests.sh 20      # games per match
# One game at a time (--workers 1) so every agent gets all 8 CPUs.
set -euo pipefail
GAMES="${1:-20}"
OUT=bench_results/mohex
mkdir -p "$OUT"
run() {  # name, agent A, name A, agent B, name B
    python3 -m agents.Group018.bench.run_series --a "$2" --name-a "$3" --b "$4" --name-b "$5" \
        --games "$GAMES" --seed 101 --out "$OUT/$1.csv" | tail -12 | tee "$OUT/$1.txt"
}
python3 -m agents.Group018.bench.speed --seconds 3 | tee "$OUT/speed.txt"
run mohex_vs_w3     "agents.Group018.experiments NoPatternsAgent" MoHex "agents.Group018.experiments W3SearchAgent" W3
run patterns_vs_w3  "agents.Group018.MyAgent MyAgent" MoHexPat "agents.Group018.experiments W3SearchAgent" W3
run patterns_vs_none "agents.Group018.MyAgent MyAgent" MoHexPat "agents.Group018.experiments NoPatternsAgent" MoHex
echo "Results in $OUT/"
