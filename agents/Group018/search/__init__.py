from agents.Group018 import config
from agents.Group018.search import book, ccore
from agents.Group018.search.fastboard import FastBoard, RED, BLUE, SIZE, coords, index
from agents.Group018.search.mcts import search as py_search
from src.Colour import Colour


def search(board, to_move, budget_sec, priors=None):
    """(best cell, root visit counts). Compiled core if built, else Python."""
    if ccore.AVAILABLE and getattr(config, "USE_C_CORE", True):
        return ccore.search(board, to_move, budget_sec, priors=priors)
    return py_search(board, to_move, budget_sec)   # Python fallback ignores priors


def _prior_list(priors):
    """{(x, y): p} or a list of 121 floats -> list of 121 floats (or None)."""
    if priors is None:
        return None
    if isinstance(priors, dict):
        out = [0.0] * (SIZE * SIZE)
        for (x, y), p in priors.items():
            out[index(x, y)] = float(p)
        return out
    return [float(p) for p in priors]


def best_move(state, budget_sec, priors=None):
    """Return the best move for state.to_play as an (x, y) tuple.

    priors (#35): optional {(x, y): probability} or 121 floats, e.g. from
    the CNN, used as a progressive bias at the root.
    """
    board = FastBoard.from_engine_board(state.board)
    to_move = RED if state.to_play == Colour.RED else BLUE
    cell = book.lookup(board.cells, to_move)      # opening book (#39): instant
    if cell is None:
        cell, _ = search(board, to_move, budget_sec, _prior_list(priors))
    return coords(cell)


def teacher_move(state, budget_sec):
    """Return the best move as (x, y) plus root visit counts (list of 121) for CNN training data."""
    board = FastBoard.from_engine_board(state.board)
    to_move = RED if state.to_play == Colour.RED else BLUE
    cell, visits = search(board, to_move, budget_sec)
    return coords(cell), visits
