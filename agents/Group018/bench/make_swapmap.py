"""Swap map (#40): which Red first moves are worth swapping, measured by search.

11x11 Hex openings are not solved, so instead of a fixed rule (knowledge/
opening.py swaps anything outside the outer two rings) we search every first
move: Blue to move with Red's stone on the board. If Blue's best win rate is
below 50%, Red's stone is strong and Blue should swap.

Also suggests Red's own opening: the cell whose value is closest to 50%,
so an opponent can't gain by swapping or by not swapping (the pie rule).

Output: knowledge/swap_map.json {"x,y": red_win_rate, ...}. Run in Docker:
    python3 -m agents.Group018.bench.make_swapmap --budget 10
"""

from __future__ import annotations

import argparse
import json
import os

from agents.Group018.search import ccore
from agents.Group018.search.fastboard import BLUE, RED, SIZE, FastBoard, index

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "knowledge", "swap_map.json")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--budget", type=float, default=10.0)
    p.add_argument("--threads", type=int, default=None)
    p.add_argument("--out", default=OUT)
    args = p.parse_args(argv)
    try:
        with open(args.out) as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    # Symmetry: a first move and its 180-degree rotation have the same value.
    for x in range(SIZE):
        for y in range(SIZE):
            k, kr = f"{x},{y}", f"{SIZE - 1 - x},{SIZE - 1 - y}"
            if k in data:
                continue
            if kr in data:
                data[k] = data[kr]
                continue
            fb = FastBoard()
            fb.cells[index(x, y)] = RED
            ccore.reset()
            ccore.search(fb, BLUE, args.budget, threads=args.threads, reuse=False)
            data[k] = round(1.0 - ccore.last_stats["win_rate"], 4)   # Red's win rate
            with open(args.out, "w") as f:
                json.dump(data, f, sort_keys=True)
            print(f"({x},{y}): Red wins {data[k]:.1%}", flush=True)
    print("\nRed win rate by first move (swap if > 50%):")
    for x in range(SIZE):
        print(" " * x + " ".join(f"{100 * data[f'{x},{y}']:3.0f}" for y in range(SIZE)))
    best = min(data, key=lambda k: abs(data[k] - 0.5))
    print(f"\nmost balanced opening for Red: ({best}) at {data[best]:.1%}")


if __name__ == "__main__":
    main()
