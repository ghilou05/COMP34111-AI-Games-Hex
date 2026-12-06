from agents.Group018.config import (
    DEFAULT_MOVE_BUDGET_SEC,
    TIGHT_MOVE_BUDGET_SEC,
    TIGHT_SCORE_ABS,
)
from agents.Group018.core import BoardState
from agents.Group018.knowledge.evaluate import evaluate
from agents.Group018.knowledge.opening import opening_or_swap
from agents.Group018.knowledge.tactics import tactical_move
from agents.Group018.search import best_move
from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move


class MyAgent(AgentBase):
    """Stage 1: opening/swap → tactics → UCT MCTS within a per-move time budget."""

    def __init__(self, colour: Colour):
        super().__init__(colour)

    def _move_budget_sec(self, state: BoardState) -> float:
        score = evaluate(state)
        if abs(score) <= TIGHT_SCORE_ABS:
            return TIGHT_MOVE_BUDGET_SEC
        return DEFAULT_MOVE_BUDGET_SEC

    def make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        state = BoardState.from_board(board, to_play=self.colour)

        if turn == 1 and self.colour == Colour.RED:
            opening = opening_or_swap(state, turn, opp_move)
            if opening is not None:
                return opening

        if turn == 2 and self.colour == Colour.BLUE:
            swap_or_none = opening_or_swap(state, turn, opp_move)
            if swap_or_none is not None:
                return swap_or_none

        tactical = tactical_move(state)
        if tactical is not None:
            return tactical

        x, y = best_move(state, self._move_budget_sec(state))
        return Move(x, y)