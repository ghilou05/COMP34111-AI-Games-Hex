"""Train pattern weights (gammas) for the MoHex-style priors (#38).

Method: Coulom's minorization-maximization (MM), as in MoHex 2.0 (Huang et
al. 2013), with one feature per candidate move: (local, pattern key). Each
training position is a "competition" between all empty cells, won by the
move the teacher played. Update, for every feature f:

    gamma_f = (wins_f + A) / (sum over positions j of count_fj / E_j + A)

where E_j is the sum of gammas of all candidates in position j. A is a
prior of A virtual wins and A virtual competitions at gamma 1, which keeps
rare patterns near 1 (we have far less data than MoHex had).

Input: teacher JSONL rows from bench/selfplay.py. Output: search/patterns.txt
("local key gamma" per line), which search/ccore.py loads at start-up.

    python3 -m agents.Group018.bench.train_patterns teacher_data/*.jsonl
"""

from __future__ import annotations

import argparse
import json
import os
from collections import defaultdict

from agents.Group018.bench.patterns import EMPTY, NPAT, is_local, pattern_key

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "search", "patterns.txt")


def load_positions(paths):
    """[(winner feature, [features of all candidates])]."""
    rows = []
    for path in paths:
        with open(path) as f:
            rows += [json.loads(line) for line in f if line.strip()]
    rows.sort(key=lambda r: (str(r.get("source", path)), r["game"], r["ply"]))
    positions, prev = [], None
    for r in rows:
        cells, me, move = r["cells"], r["to_move"], r["move"]
        last = None
        if prev is not None and prev["game"] == r["game"] and prev["ply"] == r["ply"] - 1:
            last = prev["move"]
        else:  # first saved move of a game: find the opponent's stone not in prev
            last = None
        feats = [(is_local(c, last), pattern_key(cells, c, me)) for c in range(len(cells)) if cells[c] == EMPTY]
        win = (is_local(move, last), pattern_key(cells, move, me))
        positions.append((win, feats))
        prev = r
    return positions


def train(positions, iters=30, prior=1.0):
    gamma = defaultdict(lambda: 1.0)
    wins = defaultdict(float)
    counts = []
    for win, feats in positions:
        wins[win] += 1
        c = defaultdict(int)
        for f in feats:
            c[f] += 1
        counts.append(c)
    for _ in range(iters):
        denom = defaultdict(float)
        for c in counts:
            e = sum(gamma[f] * k for f, k in c.items())
            for f, k in c.items():
                denom[f] += k / e
        for f in denom:
            gamma[f] = (wins[f] + prior) / (denom[f] + prior)
    return dict(gamma), wins


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("jsonl", nargs="+")
    p.add_argument("--out", default=OUT)
    p.add_argument("--iters", type=int, default=30)
    p.add_argument("--prior", type=float, default=1.0, help="virtual wins/competitions per pattern")
    args = p.parse_args(argv)
    positions = load_positions(args.jsonl)
    gamma, wins = train(positions, args.iters, args.prior)
    with open(args.out, "w") as f:
        f.write(f"# local key gamma; {len(positions)} positions, MM {args.iters} iters, prior {args.prior}\n")
        for (local, key), g in sorted(gamma.items()):
            f.write(f"{local} {key} {g:.6g}\n")
    top = sorted(gamma.items(), key=lambda kv: -kv[1])[:5]
    print(f"{len(positions)} positions, {len(gamma)} patterns -> {args.out}")
    print("strongest:", [(k, round(g, 2), int(wins[k])) for k, g in top])


if __name__ == "__main__":
    main()
