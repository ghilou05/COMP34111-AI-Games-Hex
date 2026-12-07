"""Run every benchmark experiment, one after another, with one command.

Run from the repo root and leave it going:

    python3 -m agents.Group018.bench.run_all

Useful options:
    --list              show the experiments and stop
    --only a,b          run just these experiments (names from --list)
    --quick             2 games each, to check everything works first
    --version TAG       label stored in every CSV row (default v1-stage1)

Results:
* each experiment writes bench_results/<name>.csv (+ a _logs folder)
* every summary is appended to bench_results/all_summaries.txt as soon as
  that experiment finishes, so you can read results while the rest run
* if you stop it (Ctrl+C) and start it again, experiments whose CSV already
  has all its games are skipped; an unfinished one starts again from scratch

Safety tests run first (fast), the slow course-MCTS games last.
"""

from __future__ import annotations

import argparse
import csv
import time
from datetime import datetime
from pathlib import Path

from agents.Group018.bench.run_series import play_series, summarise

MY = "agents.Group018.MyAgent MyAgent"
EXP = "agents.Group018.experiments "
NAIVE = "agents.DefaultAgents.NaiveAgent NaiveAgent"
COURSE = "agents.MCTSAgent.MCTSAgent MCTSAgent"

# (name, agent A, name A, agent B, name B, games, workers, seed)
# workers > 1 only where timing doesn't affect the result.
EXPERIMENTS = [
    # 1. Safety: nasty opponents. Expect all ours (WIN or opponent BAD_MOVE).
    ("safety_validagent", MY, "MyAgent", "agents.TestAgents.ValidAgent ValidAgent", "ValidAgent", 10, 4, 1),
    ("safety_swapper", MY, "MyAgent", "agents.TestAgents.SwapperAgent SwapperAgent", "Swapper", 4, 4, 1),
    ("safety_cheater", MY, "MyAgent", "agents.TestAgents.SampleGroups.Group1.CheatAgent CheatAgent", "Cheater", 4, 4, 1),
    ("safety_crasher", MY, "MyAgent", "agents.TestAgents.SampleGroups.Group2.CrashAgent CrashAgent", "Crasher", 4, 4, 1),
    ("seed_check_vs_naive", MY, "MyAgent", NAIVE, "Naive", 20, 4, 100),
    # 2. Ablations: MyAgent vs itself with one thing changed. Timing matters: 1 worker.
    ("bridge_vs_plain", EXP + "BridgeRolloutAgent", "Bridge", EXP + "PlainRolloutAgent", "Plain", 100, 1, 1),
    ("knowledge_vs_puremcts", MY, "MyAgent", EXP + "PureMCTSAgent", "PureMCTS", 100, 1, 1),
    ("myagent_vs_quick", MY, "MyAgent", EXP + "QuickAgent", "Quick", 100, 1, 1),
    ("longthink_vs_myagent", EXP + "LongThinkAgent", "LongThink", MY, "MyAgent", 100, 1, 1),
    # 3. Course MCTS (slow, ~5 min/game). Count TIMEOUT games separately.
    ("puremcts_vs_coursemcts", EXP + "PureMCTSAgent", "PureMCTS", COURSE, "CourseMCTS", 20, 1, 1),
    ("longthink_vs_coursemcts", EXP + "LongThinkAgent", "LongThink", COURSE, "CourseMCTS", 20, 1, 1),
]


def finished_games(csv_path: Path) -> int:
    if not csv_path.exists():
        return 0
    with open(csv_path) as f:
        return sum(1 for _ in csv.DictReader(f))


def main(argv=None):
    p = argparse.ArgumentParser(description="Run all Group 18 benchmark experiments in order.")
    p.add_argument("--list", action="store_true", help="show the experiments and stop")
    p.add_argument("--only", default="", help="comma-separated experiment names to run")
    p.add_argument("--quick", action="store_true", help="2 games each, as a smoke test")
    p.add_argument("--version", default="v1-stage1")
    p.add_argument("--results", type=Path, default=Path("bench_results"))
    p.add_argument("--hex", dest="hex_path", type=Path, default=Path("Hex.py"))
    args = p.parse_args(argv)

    if args.list:
        for name, _, na, _, nb, games, workers, seed in EXPERIMENTS:
            print(f"{name:<26} {na} vs {nb}: {games} games, {workers} worker(s), seed {seed}")
        return

    chosen = [e for e in EXPERIMENTS if not args.only or e[0] in args.only.split(",")]
    unknown = set(filter(None, args.only.split(","))) - {e[0] for e in EXPERIMENTS}
    if unknown:
        p.error(f"unknown experiment(s): {', '.join(sorted(unknown))} (see --list)")

    hex_path = args.hex_path.resolve()
    if not hex_path.exists():
        p.error(f"can't find {hex_path}: run from the repo root or pass --hex")

    results = args.results / "quick" if args.quick else args.results
    results.mkdir(parents=True, exist_ok=True)
    summary_file = results / "all_summaries.txt"

    for i, (name, a, na, b, nb, games, workers, seed) in enumerate(chosen, 1):
        if args.quick:
            games, workers = 2, min(workers, 2)
        out = results / f"{name}.csv"
        header = f"[{i}/{len(chosen)}] {name}: {na} vs {nb}, {games} games"

        if finished_games(out) >= games:
            print(f"{header} -- already done, skipping")
            continue

        print(f"\n{header} (started {datetime.now():%H:%M})", flush=True)
        cfg = argparse.Namespace(
            a=a, b=b, name_a=na, name_b=nb, games=games, seed=seed, out=out,
            log_dir=out.with_name(out.stem + "_logs"), version=args.version,
            workers=workers, board_size=None, hex_path=hex_path, game_timeout=900,
        )
        start = time.time()
        rows = play_series(cfg)
        text = summarise(rows, na, nb)
        minutes = (time.time() - start) / 60
        print(text)
        with open(summary_file, "a") as f:
            f.write(f"=== {name} ({datetime.now():%Y-%m-%d %H:%M}, {minutes:.0f} min, "
                    f"version {args.version}) ===\n{text}\nCSV: {out}\n\n")

    print(f"\nAll done. Summaries: {summary_file}")


if __name__ == "__main__":
    main()