"""Speed metrics for the search (issue #18).

Measures, on whatever machine it runs on:
  1. rollouts per second: plain random fill vs bridge-saving rollouts
  2. MCTS iterations per second (sum of root visits / time) on an empty
     board and on a mid-game board
  3. old engine-board rollouts per second, for the before/after comparison
  4. the compiled core (search/libhexcore.so, if built): rollouts/s and
     MCTS iterations/s on 1 thread and on all threads (#29-#31)

Run from the repo root, ideally inside the course Docker image (amd64, 8 CPUs),
because that is what the marking machine looks like:

    python3 -m agents.Group018.bench.speed
    python3 -m agents.Group018.bench.speed --seconds 5   # longer, steadier numbers
"""

from __future__ import annotations

import argparse
import platform
import random
import time

from agents.Group018 import config
from agents.Group018.search.fastboard import RED, BLUE, FastBoard

try:
    from agents.Group018.knowledge.rollout import bridge_rollout
except ImportError:  # bridge rollouts not merged on this branch yet
    bridge_rollout = None
from agents.Group018.search import ccore
from agents.Group018.search.mcts import search


def per_second(fn, seconds: float) -> float:
    """Call fn() repeatedly for `seconds` and return calls per second."""
    n, start = 0, time.perf_counter()
    while time.perf_counter() - start < seconds:
        fn()
        n += 1
    return n / (time.perf_counter() - start)


def mid_game_board(stones: int = 40, seed: int = 0) -> FastBoard:
    """A board with `stones` random stones, alternating colours, Red to move."""
    rng = random.Random(seed)
    fb = FastBoard()
    cells = fb.empty_cells()
    rng.shuffle(cells)
    for i, cell in enumerate(cells[:stones]):
        fb.play(cell, RED if i % 2 == 0 else BLUE)
    return fb


def iterations_per_second(board: FastBoard, seconds: float, bridge: bool) -> float:
    config.USE_BRIDGE_ROLLOUT = bridge
    start = time.perf_counter()
    _, visits = search(board, RED, seconds)
    return sum(visits) / (time.perf_counter() - start)


def c_iterations_per_second(board: FastBoard, seconds: float, bridge: bool, threads: int) -> float:
    ccore.reset()
    start = time.perf_counter()
    ccore.search(board, RED, seconds, threads=threads, bridge=bridge, extend=False, reuse=False)
    return ccore.last_stats["iterations"] / (time.perf_counter() - start)


def old_engine_rollouts(seconds: float) -> float:
    """Random rollouts the slow way: engine BoardState, deep-copied every move."""
    from agents.Group018.core import BoardState
    from src.Board import Board
    from src.Colour import Colour

    s0 = BoardState.from_board(Board(11), to_play=Colour.RED)

    def one():
        s = s0
        while True:
            legal = s.legal_moves()
            if not legal:
                break
            s = s.apply_move(random.choice(legal))
        s.has_won(Colour.RED)

    return per_second(one, seconds)


def main(argv=None):
    p = argparse.ArgumentParser(description="Search speed metrics.")
    p.add_argument("--seconds", type=float, default=3.0, help="time per measurement")
    args = p.parse_args(argv)
    t = args.seconds
    original = getattr(config, "USE_BRIDGE_ROLLOUT", False)

    print(f"Machine: {platform.machine()}, {platform.processor() or 'unknown CPU'}, "
          f"Python {platform.python_version()}")
    print(f"{t:.0f} s per measurement\n")

    empty, mid = FastBoard(), mid_game_board()
    rows = [
        ("Old engine board, plain rollouts/s (empty)", old_engine_rollouts(t)),
        ("FastBoard plain rollouts/s (empty)", per_second(lambda: empty.rollout(RED), t)),
        ("MCTS iterations/s, plain rollouts (empty)", iterations_per_second(empty, t, bridge=False)),
        ("MCTS iterations/s, plain rollouts (40 stones)", iterations_per_second(mid, t, bridge=False)),
    ]
    if bridge_rollout is not None:
        rows += [
            ("FastBoard bridge rollouts/s (empty)", per_second(lambda: bridge_rollout(empty.cells, RED), t)),
            ("MCTS iterations/s, bridge rollouts (empty)", iterations_per_second(empty, t, bridge=True)),
            ("MCTS iterations/s, bridge rollouts (40 stones)", iterations_per_second(mid, t, bridge=True)),
        ]
    else:
        print("(bridge rollouts not on this branch yet: skipping those rows)\n")
    config.USE_BRIDGE_ROLLOUT = original

    if ccore.AVAILABLE:
        import os
        n = min(8, os.cpu_count() or 1)
        rows += [
            ("C core plain rollouts/s (empty)", ccore.rollout_rate(empty.cells, RED, False, t)),
            ("C core bridge rollouts/s (empty)", ccore.rollout_rate(empty.cells, RED, True, t)),
            ("C MCTS iterations/s, bridge, 1 thread (empty)", c_iterations_per_second(empty, t, True, 1)),
            ("C MCTS iterations/s, bridge, 1 thread (40 stones)", c_iterations_per_second(mid, t, True, 1)),
            (f"C MCTS iterations/s, bridge, {n} threads (empty)", c_iterations_per_second(empty, t, True, n)),
            (f"C MCTS iterations/s, bridge, {n} threads (40 stones)", c_iterations_per_second(mid, t, True, n)),
        ]
    else:
        print("(search/libhexcore.so not built: skipping the C rows; run build.sh)\n")

    width = max(len(name) for name, _ in rows)
    for name, value in rows:
        print(f"{name:<{width}}  {value:>10,.0f}")


if __name__ == "__main__":
    main()
