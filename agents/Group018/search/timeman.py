"""Time manager (#28): how long to think this move.

The engine gives each player 300 s per game. We only see our own time, so
MyAgent times every make_move call and tells us. Spread what is left over the
moves we still expect to play, keep a reserve for overhead, and never go above
the agent's own per-move cap (speed is also marked: mean time per move).
"""

from __future__ import annotations

TOTAL_SEC = 300.0
RESERVE_SEC = 20.0      # process start-up, engine overhead, slow machines
MIN_MOVES_LEFT = 8      # never plan as if the game ends in fewer of our moves
MIN_BUDGET_SEC = 0.05


# Phase weights: spend the clock where games are decided. Inspired by
# how strong engines budget time (and last year's top agent): little in the
# opening (book/simple moves), most in the middlegame, little in the endgame.
PHASES = [(100, 0.5), (80, 1.0), (40, 1.6), (20, 1.0), (0, 0.6)]   # (empties above, weight)


def phase_weight(empty_cells):
    for above, w in PHASES:
        if empty_cells > above:
            return w
    return PHASES[-1][1]


class TimeManager:
    def __init__(self, total=TOTAL_SEC, reserve=RESERVE_SEC):
        self.total = total
        self.reserve = reserve
        self.used = 0.0

    def record(self, seconds):
        """Add the wall time one of our moves took."""
        self.used += seconds

    def budget(self, empty_cells, cap, phases=False):
        """Seconds to search now, given the empty cells and a per-move cap.

        phases=True weights the even share by game phase (PHASES)."""
        left = self.total - self.reserve - self.used
        our_moves_left = max(empty_cells / 2.0, MIN_MOVES_LEFT)
        share = left / our_moves_left
        if phases:
            share *= phase_weight(empty_cells)
        return max(MIN_BUDGET_SEC, min(cap, share))
