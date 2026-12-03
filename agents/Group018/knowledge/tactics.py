"""
Win-in-one and block-in-one. I.e. For both players,
is there a move that guarantees them an immediate win.

The point of this is so that if ther's such a move for our agent, we can play that move, 
and if there is such a move for the opposition, we can block that move

This is called by MyAgent once per move, before Layomi's MCTS runs.
If we find such a move as specific above, we play it immediately.
If not, Layomi's MCTS runs.
"""

from __future__ import annotations

from src.Move import Move

# TODO: Maybe just change this to import * if its going to import everything anyway
from agents.Group018.knowledge.grid import (
    EMPTY,
    has_won,
    my_colour,
    other,
    to_grid,
)

# TODO: rename this method to be a bit more accurate
def find_tactical_cell(grid: list[list[int]], me: int) -> tuple[int, int] | None:
    """
    On a plain grid, return the cell that wins now or blocks a loss now

    1. If one of my moves would complete my chain and grant me a win, return that move
    2. Else if one opponent move would complete their chain, return that move so I can block it
    3. Else return None
    
    Grid is changed while testing but always put back exactly as it was
    """

    size = len(grid)
    opp = other(me)
    empties = [(x, y) for x in range(size) for y in range(size) if grid[x][y] == EMPTY]

    # TODO: What is the time complexity of these for loops, and how can we speed them up

    # First check, can I win with one move
    for x, y in empties:
        grid[x][y] = me
        won = has_won(grid, me)
        grid[x][y] = EMPTY
        if won:
            return (x, y)

    # Second check, can the opponent win with one move
    for x, y in empties:
        grid[x][y] = opp
        opp_win = has_won(grid, opp)
        grid[x][y] = EMPTY
        if opp_win:
            # Even if they have two different winning cells, we can't stop both
            # Blocking one is the best we can do here
            return (x, y)

    return None


# TODO: This feels quite redundant to have two separate functions, we could combine these into one function
def tactical_move(state) -> Move | None:
    """
    Contract function: BoardState -> winning or blocking Move, or none
    """
    cell = find_tactical_cell(to_grid(state), my_colour(state))
    return None if cell is None else Move(cell[0], cell[1])
    