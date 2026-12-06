"""
Plain-grid helpers shared by all knowledge code

BoardState (in the core module) deep copies the whole engine board on every
apply_move / has_won call. This is fine once per move but far too slow to do 
hunderds of times, so knowledge code converts the state ONCE into a plain list-of-lists grid
and does all its work on that

Grid format: grid[x][y], x = row (0 = top), y = column (0 = left).
VALUES: EMPTY = 0, RED = 1, BLUE = 2.
"""

# TODO: Do we actually need this import?
from __future__ import annotations

from src.Colour import Colour

EMPTY = 0
RED = 1
BLUE = 2

# The six neighbours of a hex cell, as (row change, column change).
# Same order and values as the displacements in src/Tile.py.
DIRS = [(-1, 0), (-1, 1), (0, 1), (1, 0), (1, -1), (0, -1)]

# How exactly does this convert it into a list of integers?
def to_grid(state) -> list[list[int]]:
    """
    BoardState -> plain grid. Read-only: never changes the state.
    """
    to_int = {None: EMPTY, Colour.RED: RED, Colour.BLUE: BLUE }
    return [[to_int[tile.colour] for tile in row] for row in state.board.tiles]

def my_colour(state) -> int:
    """
    The colour whose turn it is (us), as RED (1) or BLUE (2).
    """
    return RED if state.to_play == Colour.RED else BLUE

def other(colour: int) -> int:
    """
    Returns the opposing colour to the input, i.e.
    RED -> BLUE, BLUE -> RED
    """
    return BLUE if colour == RED else RED

def neighbours(x: int, y: int, size: int):
    """
    Yield every on-board neighbour of cell (x,y)
    """
    for dx, dy in DIRS:
        nx, ny = x + dx, y + dy
        if 0 <= nx < size and 0 <= ny < size:
            yield nx, ny

def has_won(grid: list[list[int]], colour: int) -> bool:
    """
    True if `colour` has a connected chain between its two edges.
    
    Red joins the top row to the bottom row; Blue joins the left column to the right column. 
    Works by flood-filling from the starting edge.

    Say Red has a stone at (0,3). 
    Because it's in the top row, it starts on the stack. 
    We pop it and look at its neighbours. 
    Any neighbour that is also Red and hasn't been seen before gets added to the stack.
    We repeat this with every stone we add. 
    If we ever pop a stone on the bottom row, we return True. 
    If the stack runs out first, we return False.

    The stack initially has all red pieces in the top row, i.e. red's starting row, 
    so we repeat this process for each of red's starting pieces.

    """
    size = len(grid)
    if colour == RED:
        stack = [(0, y) for y in range(size) if grid[0][y] == RED]
    else:
        stack = [(x, 0) for x in range(size) if grid[x][0] == BLUE]

    seen = set(stack)
    while stack:
        x, y = stack.pop()
        if (colour == RED and x == size - 1) or (colour == BLUE and y == size - 1):
            return True
        for nx, ny in neighbours(x, y, size):
            if (nx, ny) not in seen and grid[nx][ny] == colour:
                seen.add((nx, ny))
                stack.append((nx, ny))
    return False