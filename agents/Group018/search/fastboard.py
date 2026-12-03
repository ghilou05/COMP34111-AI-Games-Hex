"""
What is this? This is a lightweight hex board for rollouts

Why: BoardState deep-copies 121 Tile objects per move, which is too slow
for thousands of rollouts per move.

Representation: flat list of 121 ints (0 empty, 1 Red, 2 Blue);
cell (x, y) is index x * 11 + y.
Provides: neighbour table, empty_cells, play, rollout, red_has_won.

"""
import random
from src.Colour import Colour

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


NEIGHBOUR_OFFSETS = [(0, -1), (0, 1), (-1, 0), (-1, 1), (1, -1), (1, 0)]

NEIGHBOURS = []
for x in range(SIZE):
    for y in range(SIZE):
        cell_neighbours = []
        for dx, dy in NEIGHBOUR_OFFSETS:
            nx, ny = x + dx, y + dy             # the neighbour's coordinates
            if 0 <= nx < SIZE and 0 <= ny < SIZE :  # both nx and ny are on the board
                cell_neighbours.append(index(nx,ny))    # store its flat index
        NEIGHBOURS.append(cell_neighbours)

class FastBoard:

    def __init__(self):
        self.cells = [EMPTY] * SIZE * SIZE


    def empty_cells(self):
        return [i for i in range(SIZE * SIZE) if self.cells[i] == EMPTY]
        

    def play(self, cell, colour):
        self.cells[cell] = colour

    
    def red_has_won(self):
        """True if Red has a chain from the top row to the bottom row."""
        visited = [False] * (SIZE * SIZE)
        stack = []

        # 1. start from every Red stone in the top row
        for i in range(SIZE):
            if self.cells[i] == RED:
                stack.append(i)
                visited[i] = True

        # 2. keep following Red neighbours
        while stack:
            cell = stack.pop()
            if cell >= index(SIZE - 1, 0):          # reached the bottom row?
                return True
            for n in NEIGHBOURS[cell]:
                if not visited[n] and self.cells[n] == RED:
                    visited[n] = True
                    stack.append(n)

        return False

    
    def rollout(self, to_move):
        """Play out the rest of the game randomly; return True if Red wins.

        Works on a copy, so the board the tree is exploring is not changed.
        """
        sim = FastBoard()
        sim.cells = self.cells.copy()      # cheap list copy, self stays untouched
        empties = sim.empty_cells()
        random.shuffle(empties)

        colour = to_move
        for cell in empties:
            sim.play(cell, colour)
            colour = BLUE if colour == RED else RED # switch to the other colour

        return sim.red_has_won()

    @classmethod
    def from_engine_board(cls, board):
        """Build a FastBoard from the engine's Board."""
        fb = FastBoard()
        for x in range(SIZE):
            for y in range(SIZE):
                colour = board.tiles[x][y].colour
                if colour == Colour.RED:
                    fb.cells[index(x, y)] = RED
                elif colour == Colour.BLUE:
                    fb.cells[index(x, y)] = BLUE
        return fb