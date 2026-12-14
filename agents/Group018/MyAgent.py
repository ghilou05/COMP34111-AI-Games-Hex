"""
Group 18's agent (Stage 1): knowledge + MCTS.

Each move, in order:
1. opening_or_swap   - turn 1 opening (1, 2) / turn 2 swap decision
2. tactical_move     - win now or block opponent's win
3. best_move         - MCTS search, with a fixed time per move

If anything raises an exception, play the move from a short Python search
instead of crashing (a random legal move only if that fails too)
"""

from __future__ import annotations

import random
import sys
import time
import traceback

from agents.Group018 import config
from agents.Group018.core import BoardState
from agents.Group018.knowledge.opening import opening_or_swap
from agents.Group018.knowledge.tactics import tactical_move
from agents.Group018.search import best_move
from agents.Group018.search.fastboard import BLUE, RED, FastBoard, coords
from agents.Group018.search.mcts import search as py_search
from agents.Group018.search.timeman import TimeManager
from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move


# Most thinking time per move. The time manager (search/timeman.py) may give
# less when the clock runs low; at most ~61 of our moves on 11x11.
MOVE_SECONDS = 1.0

# Thinking time for the fallback search after an error.
FALLBACK_SECONDS = 0.2


class MyAgent(AgentBase):
    """
    Opening/swap -> win/block -> MCTS
    """

    move_seconds = MOVE_SECONDS

    def __init__(self, colour: Colour):
        super().__init__(colour)
        self.clock = TimeManager()

    def make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        start = time.perf_counter()
        try:
            return self._choose(turn, board, opp_move)
        finally:
            self.clock.record(time.perf_counter() - start)

    def _budget(self, board: Board) -> float:
        if not getattr(config, "USE_TIME_MANAGER", False):
            return self.move_seconds
        empties = sum(t.colour is None for row in board.tiles for t in row)
        return self.clock.budget(empties, self.move_seconds, phases=getattr(config, "USE_PHASE_TIME", False))

    def _choose(self, turn: int, board: Board, opp_move: Move | None) -> Move:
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

            x, y = best_move(state, self._budget(board)) # Calls MCTS search
            return Move(x, y)
        except Exception:
            # Don't crash: report the bug and play from a short Python search
            print("MyAgent error, using the fallback search:", file=sys.stderr)
            traceback.print_exc()
            return self._fallback(board)

    def _fallback(self, board: Board) -> Move:
        """Move from a short Python MCTS (no C core, no network); random if that fails too."""
        try:
            to_move = RED if self.colour == Colour.RED else BLUE
            cell, _ = py_search(FastBoard.from_engine_board(board), to_move, FALLBACK_SECONDS)
            x, y = coords(cell)
            if board.tiles[x][y].colour is None:
                return Move(x, y)
        except Exception:
            traceback.print_exc()
        empties = [Move(t.x, t.y) for row in board.tiles for t in row if t.colour is None]
        return random.choice(empties)
