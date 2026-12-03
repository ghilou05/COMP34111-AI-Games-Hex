"""
Opening move and swap decision (the pie rule).

Moving first in Hex is a big advantage, so on turn 2 Blue may "swap".:
return Move(-1, -1) and take Red's first stone on its own. That changes what a good first move is:

* Too strong (e.g. the centre): Blue just swaps and gets it.
* Too weak (e.g. a corner): Blue doesn't swap and is ahead.

So, Red wants a first move that's roughly balanced, and Blue wants to swap only when Red's
first stone is strong.

These rules are deliberately simple starting points. The bench should be
used to compare candidate openings and swap thresholds, then the constants below updated.
"""

from __future__ import annotations

from src.Move import Move


# TODO: we need a better way of doing this, we cannot assume that red will make the same move every time
# Red's first move. A placeholder near the top edge, away from the strong
# centre: compare candidates with the bench before trusting it.
OPENING_CELL = (1, 2)

# Blue swaps if Red's first stone is at least this many cells from every edge.
# 2 means: swap anything outside the outer two rings of the board.
SWAP_MIN_EDGE_DISTANCE = 2

SWAP = Move(-1, -1)


def edge_distance(x: int, y: int, size: int) -> int:
    """
    How many cells (x, y) is from the nearest board edge (0 = on an edge).
    """
    return min(x, y, size - 1 - x, size - 1 - y)


def opening_move(state) -> Move:
    """
    Turn 1, as Red: our first stone.
    """
    x, y = OPENING_CELL
    if state.size <= max(x, y):
        x, y = 0, 0
    return Move(x, y)


def should_swap(state, opp_move) -> bool:
    """
    Turn 2, as Blue: is Red's first stone strong enough to take?
    """
    return edge_distance(opp_move.x, opp_move.y, state.size) >= SWAP_MIN_EDGE_DISTANCE


def opening_or_swap(state, turn: int, opp_move) -> Move | None:
    """
    One call for MyAgent: returns a Move on turns 1-2 when a rule applies, else None.

    This is the ONLY Place that ever returns the swap move, and it only does so on turn 2.
    A swap on any other turn is an illegal move and loses.
    """
    if turn == 1:
        return opening_move(state)
    if turn == 2 and opp_move is not None and should_swap(state, opp_move):
        return SWAP
    return None