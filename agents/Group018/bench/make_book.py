"""Build the opening book (#39) with long C-core searches.

Positions covered (11x11), matching knowledge/opening.py:
  * Red to move on turn 3: our opening stone (opening_cell()), plus every Blue reply.
  * Blue to move on turn 2: every Red first move that we do NOT swap.

Each position gets one long search (default 20 s on all threads). Results are
written to search/book.json after every position, so the run can be stopped
and resumed (positions already in the file are skipped).

Run in Docker on 8 CPUs (about 192 positions x 20 s = 64 min):
    python3 -m agents.Group018.bench.make_book --budget 20
"""

from __future__ import annotations

import argparse
import json
import os
import time

from agents.Group018.knowledge.opening import opening_cell, should_swap
from agents.Group018.search import book, ccore
from agents.Group018.search.fastboard import BLUE, RED, SIZE, FastBoard, index


class _State:
    size = SIZE


class _Move:
    def __init__(self, x, y):
        self.x, self.y = x, y


def positions():
    out = []
    first = index(*opening_cell(SIZE))
    for reply in range(SIZE * SIZE):          # turn 3, Red to move
        if reply == first:
            continue
        fb = FastBoard()
        fb.cells[first] = RED
        fb.cells[reply] = BLUE
        out.append((fb, RED))
    for cell in range(SIZE * SIZE):           # turn 2, Blue to move, no swap
        if should_swap(_State(), _Move(*divmod(cell, SIZE))):
            continue
        fb = FastBoard()
        fb.cells[cell] = RED
        out.append((fb, BLUE))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--budget", type=float, default=20.0, help="seconds per position")
    p.add_argument("--threads", type=int, default=None)
    p.add_argument("--out", default=book.BOOK_FILE)
    p.add_argument("--limit", type=int, default=None, help="only the first N positions (testing)")
    args = p.parse_args(argv)
    if not ccore.AVAILABLE:
        raise SystemExit("build the C core first: bash agents/Group018/build.sh")
    try:
        with open(args.out) as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    todo = positions()[: args.limit]
    start = time.time()
    for n, (fb, to_move) in enumerate(todo, 1):
        k = book.key(fb.cells, to_move)
        if k in data:
            continue
        ccore.reset()
        move, visits = ccore.search(fb, to_move, args.budget, threads=args.threads, reuse=False)
        data[k] = move
        with open(args.out + ".tmp", "w") as f:
            json.dump(data, f, sort_keys=True)
        os.replace(args.out + ".tmp", args.out)
        print(f"{n}/{len(todo)}: {k[:30]}... -> {divmod(move, SIZE)} "
              f"({ccore.last_stats['iterations']:,} iterations, {time.time() - start:.0f} s)", flush=True)
    print(f"book: {len(data)} positions -> {args.out}")


if __name__ == "__main__":
    main()
