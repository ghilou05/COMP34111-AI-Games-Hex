"""Training data from MoHex self-play (offline tool, not used in games).

Drives a separately built MoHex binary over GTP and records each position in
the same JSONL format as bench/selfplay.py: cells, to_move, visits (MoHex's
root visit counts), move, result.

MoHex's black moves first and joins rows 1-11: black = Red,
row number - 1 = our x, column letter = our y.

    python3 -m agents.Group018.bench.mohex_selfplay --mohex /path/to/mohex \
        --games 500 --workers 2 --time 1.0 --out teacher_data/mohex.jsonl
"""

from __future__ import annotations

import argparse
import json
import random
import subprocess
import time
from multiprocessing import Pool

from agents.Group018.knowledge.grid import has_won
from agents.Group018.search import search as our_search
from agents.Group018.search.fastboard import FastBoard

SIZE = 11
RED, BLUE = 1, 2
LETTERS = "abcdefghijk"


def to_cell(token):
    token = token.strip().lower()
    return (int(token[1:]) - 1) * SIZE + LETTERS.index(token[0])


def to_token(cell):
    x, y = divmod(cell, SIZE)
    return f"{LETTERS[y]}{x + 1}"


class GTP:
    def __init__(self, path, seconds, threads):
        self.p = subprocess.Popen([path], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, bufsize=1)
        # max_memory: by default each MoHex reserves 1-2 GB, too much for 8 at once
        for cmd in ("boardsize 11", "param_mohex max_memory 300000000",
                    f"param_mohex max_time {seconds}",
                    f"param_mohex num_threads {threads}", "param_game allow_swap 0"):
            self.send(cmd)

    def send(self, cmd):
        self.p.stdin.write(cmd + "\n")
        self.p.stdin.flush()
        lines = []
        while True:
            line = self.p.stdout.readline()
            if line == "":
                raise RuntimeError("mohex exited")
            if line.strip() == "" and lines:
                break
            if line.strip():
                lines.append(line.rstrip("\n"))
        out = " ".join(lines)
        if out.startswith("?"):
            raise RuntimeError(f"{cmd!r}: {out}")
        return out[1:].strip()

    def close(self):
        try:
            self.send("quit")
        except Exception:
            pass
        self.p.kill()
        try:
            self.p.stdin.close()
        except OSError:
            pass


def parse_count(s):
    s = s.strip()
    mult = 1
    if s.endswith("k"):
        mult, s = 1000, s[:-1]
    elif s.endswith("M"):
        mult, s = 1000000, s[:-1]
    try:
        return int(float(s) * mult)
    except ValueError:
        return 0


def parse_values(text):
    """'mohex-values' output -> 121 visit counts."""
    visits = [0] * (SIZE * SIZE)
    toks = text.split()
    for cell_tok, val in zip(toks[0::2], toks[1::2]):
        if "@" in val:
            try:
                visits[to_cell(cell_tok)] = parse_count(val.split("@", 1)[1])
            except (ValueError, IndexError):
                pass
    return visits


def winner_of(cells):
    grid = [cells[x * SIZE:(x + 1) * SIZE] for x in range(SIZE)]
    if has_won(grid, RED):
        return RED
    if has_won(grid, BLUE):
        return BLUE
    return None


def finish_with_our_search(cells, colour):
    """Play a decided position out with our own search, to get the winner."""
    board = FastBoard()
    board.cells = cells.copy()
    while winner_of(board.cells) is None:
        move, _ = our_search(board, colour, 0.05)
        board.cells[move] = colour
        colour = BLUE if colour == RED else RED
    return winner_of(board.cells)


def play_game(args):
    """One game; a game that fails for any reason is skipped, not fatal."""
    try:
        return _game(args)
    except Exception as e:  # never let one bad game stop a long run
        print(f"game {args[0]} skipped: {e}", flush=True)
        return []


def _game(args):
    game_id, path, seconds, random_opening, seed = args
    rng = random.Random(seed)
    g = GTP(path, seconds, 1)
    try:
        g.send("clear_board")
        cells = [0] * (SIZE * SIZE)
        rows, colour, winner = [], RED, None
        try:
            winner = _play(g, rng, cells, rows, game_id, seconds, random_opening)
        except RuntimeError:
            # MoHex sometimes exits once the game is decided; finish it ourselves.
            colour = RED if sum(1 for c in cells if c) % 2 == 0 else BLUE
            winner = finish_with_our_search(cells, colour)
        for r in rows:
            r["result"] = 1 if r["to_move"] == winner else -1
        return rows
    finally:
        g.close()


def _play(g, rng, cells, rows, game_id, seconds, random_opening):
    """Play one MoHex self-play game in place; return the winner."""
    colour, winner = RED, None
    for ply in range(SIZE * SIZE):
        c = "b" if colour == RED else "w"
        if ply < random_opening:
            move = rng.choice([i for i in range(SIZE * SIZE) if cells[i] == 0])
            g.send(f"play {c} {to_token(move)}")
        else:
            reply = g.send(f"reg_genmove {c}").lower()   # search, don't play yet
            if reply == "resign":
                winner = BLUE if colour == RED else RED
                break
            move = to_cell(reply)
            try:
                visits = parse_values(g.send("mohex-values"))
            except RuntimeError:          # move found without a search (e.g. proven win)
                visits = [0] * (SIZE * SIZE)
            g.send(f"play {c} {reply}")
            if sum(visits) == 0:
                visits[move] = 1
            rows.append({"game": game_id, "ply": ply, "size": SIZE, "cells": cells.copy(),
                         "to_move": colour, "visits": visits, "move": move,
                         "budget_sec": seconds, "source": "mohex"})
        cells[move] = colour
        winner = winner_of(cells)
        if winner:
            break
        colour = BLUE if colour == RED else RED
    return winner


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--mohex", required=True, help="path to the mohex binary")
    p.add_argument("--games", type=int, default=100)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--time", type=float, default=1.0, help="MoHex seconds per move")
    p.add_argument("--random-opening", type=int, default=2)
    p.add_argument("--out", default="teacher_data/mohex.jsonl")
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args(argv)
    jobs = [(i, a.mohex, a.time, a.random_opening, a.seed * 100003 + i) for i in range(a.games)]
    start, total = time.time(), 0
    with open(a.out, "a") as f, Pool(a.workers) as pool:
        for n, rows in enumerate(pool.imap_unordered(play_game, jobs), 1):
            for r in rows:
                f.write(json.dumps(r) + "\n")
            f.flush()
            total += len(rows)
            print(f"game {n}/{a.games}: {len(rows)} positions (total {total}, "
                  f"{(time.time() - start) / 60:.1f} min)", flush=True)
    print(f"Done: {total} positions in {a.out}")


if __name__ == "__main__":
    main()
