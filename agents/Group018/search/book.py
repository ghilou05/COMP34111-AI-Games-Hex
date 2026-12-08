"""Opening book (#39): precomputed moves for the first few plies.

A book move is instant (good for the speed mark) and comes from a much longer
search than we can afford in a game (good for strength). The book is built
offline by bench/make_book.py and stored in search/book.json as
{key: cell}, where key = "<to_move>:<cell>.<colour>,<cell>.<colour>,..." with
the stones sorted. Positions not in the book fall through to the search.
"""

from __future__ import annotations

import json
import os

from agents.Group018 import config

BOOK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "book.json")
_book = None


def key(cells, to_move):
    stones = ",".join(f"{i}.{c}" for i, c in enumerate(cells) if c)
    return f"{to_move}:{stones}"


def load(path=None):
    global _book
    try:
        with open(path or BOOK_FILE) as f:
            _book = {k: int(v) for k, v in json.load(f).items()}
    except (OSError, ValueError):
        _book = {}
    return len(_book)


def lookup(cells, to_move):
    """The book cell for this position, or None."""
    if not getattr(config, "USE_BOOK", True):
        return None
    if _book is None:
        load()
    cell = _book.get(key(cells, to_move))
    if cell is None or not 0 <= cell < len(cells) or cells[cell] != 0:
        return None
    return cell
