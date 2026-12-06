"""Read one Hex.py game log (-l <file>) and pull out the result.

Log format, as recorded in our Notion guide from the engine code
(CHECK THIS AGAINST A REAL LOG before trusting the numbers):

    1,Alice,RED(x=1, y=2),1234567          <- turn, player name, COLOUR(move), that
    2,Bob,REDSWAP(),2345678                    player's running total time in ns;
                                               a swap is logged as REDSWAP())
    ...
    Alice,987654321                         <- each player's total time in ns
    Bob,876543210
    winner,Alice,WIN                        <- winner NAME (not colour) and end state
    # anything starting with '#' is a crash traceback or a '# WARNING' rule check

The winner is a NAME because colours change hands after a swap, so each
agent must be given its own name with -p1Name / -p2Name.
"""

from __future__ import annotations

import re

MOVE_LINE = re.compile(r"^(\d+),([^,]+),(\w+)\((.*)\),(\d+)$")
# The real engine logs a swap as "REDSWAP()". Also accept a (-1, -1) move, just in case.
SWAP_TEXT = re.compile(r"x=-1,\s*y=-1")

NS = 1e9


def parse_log(text: str, p1_name: str, p2_name: str) -> dict:
    """Return a dict of results for one game. Never raises on odd input:
    anything it can't understand ends up as end_state 'UNPARSED'."""
    names = (p1_name, p2_name)
    times = {n: [] for n in names}          # each player's running totals, in order
    totals = {}
    winner, end_state = None, "UNPARSED"
    swapped = False
    warnings = 0
    turns = 0

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if "WARNING" in line:
                warnings += 1
            continue

        m = MOVE_LINE.match(line)
        if m:
            turn, name, colour, move_text, ns = m.groups()
            turns = max(turns, int(turn))
            if name in times:
                times[name].append(int(ns))
            if int(turn) == 2 and ("SWAP" in colour or SWAP_TEXT.search(move_text)):
                swapped = True
            continue

        parts = line.split(",")
        if parts[0] == "winner" and len(parts) >= 3:
            winner, end_state = parts[1], parts[2]
        elif len(parts) == 2 and parts[0] in names and parts[1].isdigit():
            totals[parts[0]] = int(parts[1])

    result = {
        "winner": winner or "",
        "end_state": end_state,
        "swapped": swapped,
        "turns": turns,
        "warnings": warnings,
    }
    for label, name in (("p1", p1_name), ("p2", p2_name)):
        running = times[name]
        total_ns = totals.get(name, running[-1] if running else 0)
        # Time for each move = difference between consecutive running totals.
        per_move = [b - a for a, b in zip([0] + running[:-1], running)]
        result[f"{label}_time_s"] = round(total_ns / NS, 4)
        result[f"{label}_mean_move_s"] = round(total_ns / NS / len(running), 4) if running else 0.0
        result[f"{label}_max_move_s"] = round(max(per_move) / NS, 4) if per_move else 0.0
    return result