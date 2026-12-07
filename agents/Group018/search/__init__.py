from agents.Group018.search.fastboard import FastBoard, RED, BLUE, coords
from agents.Group018.search.mcts import search
from src.Colour import Colour


def best_move(state, budget_sec, priors=None):
    """Return the best move for state.to_play as an (x, y) tuple."""
    board = FastBoard.from_engine_board(state.board)
    to_move = RED if state.to_play == Colour.RED else BLUE
    cell, _ = search(board, to_move, budget_sec)
    return coords(cell)

def teacher_move(state, budget_sec):
    """Return the best move as (x, y) plus root visit counts (list of 121) for CNN training data."""
    board = FastBoard.from_engine_board(state.board)
    to_move = RED if state.to_play == Colour.RED else BLUE
    cell, visits = search(board, to_move, budget_sec)
    return coords(cell), visits