"""
What is this? This is a lightweight hex board for rollouts

Why: BoardState deep-copies 121 Tile objects per move, which is too slow
for thousands of rollouts per move.

Representation: flat list of 121 ints (0 empty, 1 Red, 2 Blue);
cell (x, y) is index x * 11 + y.
Provides: neighbour table, empty_cells, play, rollout, red_has_won.
"""

SIZE = 11
EMPTY = 0
RED = 1
BLUE = 2


def index(x, y):
    """Convert a cell's (row, column) to its position in the flat board list.

    Purpose: the board is stored as one list of SIZE * SIZE ints, but the
    rules and the engine talk in (x, y). This is the single place where that
    translation is written.

    Mapping: x is the row, y is the column. Skip x complete rows (each SIZE
    cells long), then move y cells along: index = x * SIZE + y.
    Example (SIZE = 11): (0, 1) -> 1, (1, 0) -> 11, (10, 10) -> 120.
    """
    return x * SIZE + y


def coords(i):
    """Convert a flat list position back to its (row, column).

    Purpose: the inverse of index(), used when a chosen cell must be
    returned to the engine as Move(x, y), and for debugging.

    Mapping: divmod gives (i // SIZE, i % SIZE), i.e. how many complete rows
    fit into i (the row x) and what is left over (the column y).
    Example (SIZE = 11): 12 -> (1, 1), 120 -> (10, 10).
    """
    return divmod(i, SIZE)

    