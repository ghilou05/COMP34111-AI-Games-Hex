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


class TimeManager:
    def __init__(self, total=TOTAL_SEC, reserve=RESERVE_SEC):
        self.total = total
        self.reserve = reserve
        self.used = 0.0

    def record(self, seconds):
        """Add the wall time one of our moves took."""
        self.used += seconds

    def budget(self, empty_cells, cap):
        """Seconds to search now, given the empty cells and a per-move cap."""
        left = self.total - self.reserve - self.used
        our_moves_left = max(empty_cells / 2.0, MIN_MOVES_LEFT)
        return max(MIN_BUDGET_SEC, min(cap, left / our_moves_left))
