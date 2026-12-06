"""Bench v1: play a series of games between two agents and record every result.

Run from the repo root, for example:

    python3 -m agents.Group018.bench.run_series \\
        --a "agents.DefaultAgents.NaiveAgent NaiveAgent" \\
        --b "agents.DefaultAgents.NaiveAgent NaiveAgent" \\
        --games 100 --seed 1 --out bench_results/naive_vs_naive.csv

How it works:
* Each game is a separate run of Hex.py, exactly like a marked game
  (own processes, real clock), with its log written to a file.
* Games come in pairs with the SAME seed and colours swapped, so each agent
  plays Red in exactly half the games and luck evens out.
* One CSV row per game is written as soon as that game finishes, so a crash
  halfway through still leaves you with the results so far.
* Crashes, timeouts and illegal moves are recorded, never fatal.

Timing warning: --workers > 1 runs games at the same time, which makes the
time columns wrong (agents fight over CPUs). Use parallel runs for win
rates, and --workers 1 for speed numbers.
"""

from __future__ import annotations

import argparse
import csv
import math
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from agents.Group018.bench.logparse import parse_log

COLUMNS = [
    "game_id", "seed", "version", "p1_agent", "p2_agent", "swapped", "winner",
    "end_state", "turns", "p1_time_s", "p2_time_s", "p1_mean_move_s",
    "p2_mean_move_s", "p1_max_move_s", "p2_max_move_s", "warnings", "log_file",
]


def game_plan(games: int, seed: int):
    """(game_id, seed, a_is_p1) for each game: pairs share a seed, colours swapped."""
    for i in range(games):
        yield i, seed + i // 2, i % 2 == 0


def play_game(game_id, seed, a_is_p1, cfg) -> dict:
    """Run one game through Hex.py and return its CSV row."""
    if a_is_p1:
        p1, n1, p2, n2 = cfg.a, cfg.name_a, cfg.b, cfg.name_b
    else:
        p1, n1, p2, n2 = cfg.b, cfg.name_b, cfg.a, cfg.name_a

    log_file = (cfg.log_dir / f"game_{game_id:04d}.log").resolve()
    cmd = [sys.executable, str(cfg.hex_path.name),
           "-p1", p1, "-p1Name", n1, "-p2", p2, "-p2Name", n2,
           "--seed", str(seed), "-l", str(log_file)]
    if cfg.board_size:
        cmd += ["-b", str(cfg.board_size)]

    try:
        subprocess.run(cmd, cwd=cfg.hex_path.parent, capture_output=True,
                       text=True, timeout=cfg.game_timeout)
        text = log_file.read_text() if log_file.exists() else ""
        result = parse_log(text, n1, n2)
        if result["end_state"] == "UNPARSED":
            result["end_state"] = "NO_RESULT"      # Hex.py died without writing a result
    except subprocess.TimeoutExpired:
        result = parse_log("", n1, n2)
        result["end_state"] = "BENCH_TIMEOUT"      # whole game ran far too long

    return {"game_id": game_id, "seed": seed, "version": cfg.version,
            "p1_agent": n1, "p2_agent": n2, "log_file": str(log_file), **result}


def play_series(cfg) -> list[dict]:
    """Play every game in the plan and write the CSV as results arrive."""
    cfg.out.parent.mkdir(parents=True, exist_ok=True)
    cfg.log_dir.mkdir(parents=True, exist_ok=True)
    rows, lock = [], threading.Lock()

    with open(cfg.out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        f.flush()

        def run(job):
            row = play_game(*job, cfg)
            with lock:
                writer.writerow(row)
                f.flush()
                rows.append(row)
                print(f"game {row['game_id']:>4}: {row['p1_agent']} vs {row['p2_agent']} "
                      f"-> {row['winner'] or '?'} ({row['end_state']})", flush=True)

        with ThreadPoolExecutor(max_workers=cfg.workers) as pool:
            list(pool.map(run, game_plan(cfg.games, cfg.seed)))

    return sorted(rows, key=lambda r: r["game_id"])


def summarise(rows: list[dict], name_a: str, name_b: str) -> str:
    """Plain-text summary: win rate with a 95% range, by colour, failures, speed."""
    n = len(rows)
    if n == 0:
        return "No games played."

    def won(r, name):
        return r["winner"] == name

    wins_a = sum(won(r, name_a) for r in rows)
    rate = wins_a / n
    # 95% confidence range for the true win rate (normal approximation).
    half = 1.96 * math.sqrt(rate * (1 - rate) / n)

    as_p1 = [r for r in rows if r["p1_agent"] == name_a]
    as_p2 = [r for r in rows if r["p2_agent"] == name_a]

    def pct(part, whole):
        return f"{100 * part / whole:.0f}%" if whole else "n/a"

    def mean_move(name):
        vals = [float(r["p1_mean_move_s"]) if r["p1_agent"] == name else float(r["p2_mean_move_s"])
                for r in rows]
        return sum(vals) / len(vals)

    def max_move(name):
        return max(float(r["p1_max_move_s"]) if r["p1_agent"] == name else float(r["p2_max_move_s"])
                   for r in rows)

    states = {}
    for r in rows:
        states[r["end_state"]] = states.get(r["end_state"], 0) + 1
    failures = {s: c for s, c in states.items() if s != "WIN"}

    lines = [
        f"{n} games: {name_a} vs {name_b}",
        f"{name_a} win rate: {100 * rate:.1f}%  (95% range {100 * max(0, rate - half):.1f}% "
        f"to {100 * min(1, rate + half):.1f}%)",
        f"  when it moved first: {pct(sum(won(r, name_a) for r in as_p1), len(as_p1))} of {len(as_p1)}",
        f"  when it moved second: {pct(sum(won(r, name_a) for r in as_p2), len(as_p2))} of {len(as_p2)}",
        f"Swaps: {sum(str(r['swapped']) == 'True' for r in rows)}",
        f"Non-WIN endings: {failures if failures else 'none'}",
        f"Rule warnings: {sum(int(r['warnings']) for r in rows)}",
        f"Mean s/move: {name_a} {mean_move(name_a):.3f}, {name_b} {mean_move(name_b):.3f}",
        f"Slowest move: {name_a} {max_move(name_a):.3f}s, {name_b} {max_move(name_b):.3f}s",
    ]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description="Play a series of Hex games and write a CSV.")
    p.add_argument("--a", required=True, help='agent A, as Hex.py takes it: "module.path ClassName"')
    p.add_argument("--b", required=True, help="agent B, same format")
    p.add_argument("--name-a", default="A", help="name for agent A in logs/CSV (no commas)")
    p.add_argument("--name-b", default="B", help="name for agent B (must differ from A)")
    p.add_argument("--games", type=int, default=100)
    p.add_argument("--seed", type=int, default=1, help="first seed; pairs of games share a seed")
    p.add_argument("--out", type=Path, default=Path("bench_results/results.csv"))
    p.add_argument("--log-dir", type=Path, default=None, help="default: <out name>_logs/ next to the CSV")
    p.add_argument("--version", default="dev", help="tag for this bot version, e.g. v1.0-stage1")
    p.add_argument("--workers", type=int, default=1, help=">1 is faster but makes times unreliable")
    p.add_argument("--board-size", type=int, default=None, help="e.g. 5 for quick tests")
    p.add_argument("--hex", dest="hex_path", type=Path, default=Path("Hex.py"))
    p.add_argument("--game-timeout", type=float, default=900, help="seconds before a game is abandoned")
    cfg = p.parse_args(argv)

    if cfg.name_a == cfg.name_b:
        p.error("--name-a and --name-b must be different (the log reports the winner by name)")
    if "," in cfg.name_a or "," in cfg.name_b:
        p.error("names can't contain commas (the log is comma-separated)")
    cfg.hex_path = cfg.hex_path.resolve()
    if not cfg.hex_path.exists():
        p.error(f"can't find {cfg.hex_path}: run from the repo root or pass --hex")
    if cfg.log_dir is None:
        cfg.log_dir = cfg.out.with_name(cfg.out.stem + "_logs")

    rows = play_series(cfg)
    print()
    print(summarise(rows, cfg.name_a, cfg.name_b))
    print(f"\nCSV: {cfg.out}\nLogs: {cfg.log_dir}")


if __name__ == "__main__":
    main()