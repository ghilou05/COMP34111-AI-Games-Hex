"""Teacher self-play: generate training data for the student network (issue #17).

The teacher is our own MCTS (search/mcts.py) given a long think per move.
It plays itself from an empty board and, for every position, we save what
the search thought: the root visit counts over all 121 cells.

Run from the repo root (offline, NOT part of the submitted bot):

    python3 -m agents.Group018.bench.selfplay --games 40 --workers 8

Useful options:
    --budget SEC        thinking time per move (default config.TEACHER_BUDGET_SEC)
    --games N           number of self-play games
    --workers N         games played in parallel (one per CPU core is sensible)
    --random-opening K  play the first K moves at random, for variety (default 2)
    --out PATH          output file (default teacher_data/selfplay.jsonl)
    --seed S            base random seed (game i uses seed S + i)

Output: JSON Lines, one position per line, appended as each game finishes:
    {"game": 3, "ply": 12, "size": 11,
     "cells":  [121 ints, 0 empty / 1 red / 2 blue, index = x*11 + y],
     "to_move": 1 or 2,
     "visits": [121 ints, root visit count per cell, 0 for occupied cells],
     "move":   flat index of the move actually played,
     "result": 1 if to_move went on to win the game, else -1,
     "budget_sec": 10.0}

Random-opening moves are played but not saved (the search didn't choose them).
To turn visits into a training target, divide by their sum.
"""

from __future__ import annotations

import argparse
import json
import random
import time
from multiprocessing import Pool
from pathlib import Path

from agents.Group018 import config
from agents.Group018.knowledge.grid import has_won
from agents.Group018.search.fastboard import BLUE, RED, SIZE, FastBoard
from agents.Group018.search import search  # C core if built, else Python MCTS


def winner_of(cells: list[int]) -> int | None:
    """RED or BLUE if that colour has connected its edges, else None."""
    grid = [cells[x * SIZE:(x + 1) * SIZE] for x in range(SIZE)]
    if has_won(grid, RED):
        return RED
    if has_won(grid, BLUE):
        return BLUE
    return None


def play_game(args: tuple[int, float, int, int]) -> list[dict]:
    """Play one teacher self-play game and return its training rows."""
    game_id, budget, random_opening, seed = args
    random.seed(seed)

    board = FastBoard()
    to_move = RED
    rows = []
    ply = 0

    while True:
        winner = winner_of(board.cells)
        if winner is not None:
            break

        if ply < random_opening:
            move = random.choice(board.empty_cells())
        else:
            move, visits = search(board, to_move, budget)
            rows.append({
                "game": game_id,
                "ply": ply,
                "size": SIZE,
                "cells": board.cells.copy(),
                "to_move": to_move,
                "visits": visits,
                "move": move,
                "budget_sec": budget,
            })

        board.play(move, to_move)
        to_move = BLUE if to_move == RED else RED
        ply += 1

    for row in rows:
        row["result"] = 1 if row["to_move"] == winner else -1
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description="Generate teacher self-play data for the student network.")
    p.add_argument("--games", type=int, default=10)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--budget", type=float, default=config.TEACHER_BUDGET_SEC)
    p.add_argument("--random-opening", type=int, default=2)
    p.add_argument("--out", type=Path, default=Path("teacher_data/selfplay.jsonl"))
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--threads", type=int, default=None,
                   help="search threads per worker (C core); use 1 when --workers > 1")
    args = p.parse_args(argv)
    if args.threads is not None:
        config.SEARCH_THREADS = args.threads

    args.out.parent.mkdir(parents=True, exist_ok=True)
    jobs = [(i, args.budget, args.random_opening, args.seed + i) for i in range(args.games)]

    print(f"{args.games} games, {args.budget}s per move, {args.workers} worker(s) -> {args.out}", flush=True)
    start = time.time()
    positions = 0
    with Pool(args.workers) as pool, open(args.out, "a") as f:
        for done, rows in enumerate(pool.imap_unordered(play_game, jobs), 1):
            for row in rows:
                f.write(json.dumps(row) + "\n")
            f.flush()
            positions += len(rows)
            mins = (time.time() - start) / 60
            print(f"game {done}/{args.games}: {len(rows)} positions "
                  f"(total {positions}, {mins:.1f} min)", flush=True)

    print(f"Done: {positions} positions in {args.out}")


if __name__ == "__main__":
    main()