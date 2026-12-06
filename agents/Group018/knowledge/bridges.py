"""
Bridge saving, for use inside MCTS rollouts.

A bridge (i.e. a connection) is two of my stones that don't touch
but share two empty neighbouring cells (the "carrier").
If the opponent plays in one carrier cell, I play in the other and
the stones stay connected

An edge bridge is the same idea against my own board edge: a stone on the second row
from my edge has two empty edge cells next to it.

save_bridge is called by the search after every opponent move in a rollout
so it must be fast: it only looks at the few cells around that move.
"""

from __future__ import annotations

from agents.Group018.knowledge.grid import BLUE, EMPTY, RED, neighbours

# Each bridge, as offsets from my stone A:
# (where partner stone B is, carrier cell 1, carrier cell 2)
# The two carrier cells are the two neighbours that A and B share

BRIDGES = [
    ((-2, 1), (-1, 0), (-1, 1)),
    ((-1, 2), (-1, 1), (0, 1)),
    ((1, 1), (0, 1), (1, 0)),
    ((2, -1), (1, 0), (1, -1)),  # straight down the board (Red's direction)
    ((1, -2), (1, -1), (0, -1)),
    ((-1, -1), (0, -1), (-1, 0)),
]

def _on_board(x: int, y: int, size: int) -> bool:
    return 0 <= x < size and 0 <= y < size


def edge_carriers(x: int, y: int, me: int, size: int) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    """
    The edge-bridge carrier pairs for my stone at (x, y), if any.
 
    Red's edges are the top and bottom rows; Blue's are the left and right
    columns. A stone one row/column away from one of my edges has two
    neighbouring cells on that edge.
    """
    pairs = []
    if me == RED:
        if x == 1:
            pairs.append(((0, y), (0, y + 1)))
        if x == size - 2:
            pairs.append(((size - 1, y), (size - 1, y - 1)))
    else:
        if y == 1:
            pairs.append(((x, 0), (x + 1, 0)))
        if y == size - 2:
            pairs.append(((x, size - 1), (x - 1, size - 1)))
    return [(c1, c2) for c1, c2 in pairs if _on_board(*c1, size) and _on_board(*c2, size)]

def _other_cell(cut, c1, c2, grid):
    """
    If `cut` is one of the two carrier cells and the other is empty, return the other.
    """
    if cut == c1 and grid[c2[0]][c2[1]] == EMPTY:
        return c2
    if cut == c2 and grid[c1[0]][c1[1]] == EMPTY:
        return c1
    return None

def save_bridge(grid: list[list[int]], me: int, opp_move: tuple[int, int]) -> tuple[int, int] | None:
    """
    The opponent just played opp_move. If that cut into one of my bridges
    (stone-to-stone or stone-to-edge), return the cell that saves it. Else None.

    Only my stones touching opp_move can be affected, so we only look there.
    """
    size = len(grid)
    ox, oy = opp_move
    cut = (ox, oy)

    for ax, ay in neighbours(ox, oy, size): # A = one of my stones next to the cut
        if grid[ax][ay] != me:
            continue

        for (bdx, bdy), (c1x, c1y), (c2x, c2y) in BRIDGES:
            bx, by = ax + bdx, ay + bdy
            if not _on_board(bx, by, size) or grid[bx][by] != me:
                continue
            reply = _other_cell(cut, (ax + c1x, ay + c1y), (ax + c2x, ay + c2y), grid)
            if reply is not None:
                return reply

        for c1, c2 in edge_carriers(ax, ay, me, size):
            reply = _other_cell(cut, c1, c2, grid)
            if reply is not None:
                return reply
    return None
