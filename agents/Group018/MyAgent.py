"""
Group 18's agent (Stage 1): knowledge + MCTS.

Each move, in order:
1. opening_or_swap   - turn 1 opening (1, 2) / turn 2 swap decision
2. tactical_move     - win now or block opponent's win
3. best_move         - MCTS search, with a fixed time per move

If anything raises an exception, play a random legal move instead of crashing
"""

from __future__ import annotations

import random
import sys
import traceback

from agents.Group018.core import BoardState
from agents.Group018.knowledge.opening import opening_or_swap
from agents.Group018.knowledge.tactics import tactical_move
from agents.Group018.search import best_move
from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move


# Fixed thinking time per move. Safe: at most ~61 of our moves on 11x11,
# so about 61s of the 300s clock.
# TODO: replace this with a proper time manager.
MOVE_SECONDS = 1.0


class MyAgent(AgentBase):
    """
    Opening/swap -> win/block -> MCTS
    """

    move_seconds = MOVE_SECONDS

    def __init__(self, colour: Colour):
        super().__init__(colour)

    def make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        try:
            # Read our colour every move: it changes if a swap happens.
            state = BoardState.from_board(board, to_play=self.colour)

            move = opening_or_swap(state, turn, opp_move)
            if move is not None:
                return move
            # Assuming no unexpected nulls, this means that our opponent
            # moved first, and we shouldn't swap their first tile

            move = tactical_move(state) # checks if we can win in one more, or block an opponent's win in one move
            if move is not None:
                return move

            x, y = best_move(state, self.move_seconds) # Calls MCTS search
            return Move(x, y)
        except Exception:
            # Don't crash, fall back to any legal move, but report the bug
            print("MyAgent error, playing a random move:", file=sys.stderr)
            traceback.print_exc()
            empties = [Move(t.x, t.y) for row in board.tiles for t in row if t.colour is None]
            return random.choice(empties)
