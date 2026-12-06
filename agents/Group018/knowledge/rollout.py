"""
Bridge-saving rollout for MCTS.

Layomi's FastBoard.rollout fills every empty cell in one shuffled pass, so it never "answers"
a move and bridges get cut all the time. This version plays the random game one move at a time, and
before each move asks save_bridge whether the opponent just cut one of the mover's bridges. If so, the
mover saves it; otherwise it plays a random empty cell.

TODO: To use it in the search, swap the rollout call in search/mcts.py
red_won = board.rollout(colour) # plain random
red_won = bridge_rollout(board.cells, colour) # with bridge saving

TODO: This converts the flat FastBoard list into a grid[x][y] once per rollout so it can reuse save_bridge / has_won unchanged. A version of save_bridge that reads the flat list directly would avoid the conversion. Only worth doing if the bench shows bridge rollouts are worth their cost.
"""

from __future__ import annotations

import random

from agents.Group018.knowledge.bridges import save_bridge
from agents.Group018.knowledge.grid import EMPTY, RED, has_won, other


def bridge_rollout(cells: list[int], to_move: int, size: int = 11) -> bool:
    """
    Play the rest of the game out randomly, but always save cut bridges.

    cells:  FastBoard's flat list (index = x * size + y; 0 empty, 1 red, 2 blue). It is NOT changed.
    to_move: whose turn it is (RED = 1 or BLUE = 2).
    Returns True if Red wins, list FastBoard.rollout.
    """
    # 1. Convert the flat list to a grid ONCE. Slicing makes copies, so the caller's list is never changed.
    grid = [cells[x * size:(x + 1) * size] for x in range(size)]

    # 2. A random order for the empty cells, used whenever no bridge needs saving.
    empties = [(x, y) for x in range(size) for y in range(size) if grid[x][y] == EMPTY]
    random.shuffle(empties)
    next_random = 0

    colour = to_move
    last_move = None
    while True:
        # 3a. Did the last move cut one of my bridges? Then save it.
        move = save_bridge(grid, colour, last_move) if last_move is not None else None

        # 3b. Otherwise take the next random cell that's still empty (some may have been used up by bridge-saving moves)
        if move is None:
            while next_random < len(empties):
                x, y = empties[next_random]
                next_random += 1
                if grid[x][y] == EMPTY:
                    move = (x, y)
                    break

            if move is None:
                break

        grid[move[0]][move[1]] = colour
        last_move = move
        colour = other(colour)

    # 4. On a full Hex board exactly one player has connected.
    return has_won(grid, RED)
