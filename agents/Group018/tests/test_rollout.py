"""Tests for knowledge/rollout.py. Run from the repo root:  python3 -m pytest agents/Group018/tests"""

import random

from agents.Group018.knowledge.grid import BLUE, EMPTY, RED
from agents.Group018.knowledge.rollout import bridge_rollout
from agents.Group018.search.fastboard import FastBoard

SIZE = 11


def flat(stones):
    """Flat FastBoard-style list with the given {(x, y): colour} stones."""
    cells = [EMPTY] * (SIZE * SIZE)
    for (x, y), c in stones.items():
        cells[x * SIZE + y] = c
    return cells


# Red has a chain of vertical bridges from top to bottom, plus an edge bridge at
# each end: (1,6) (3,5) (5,4) (7,3) (9,2). With correct answers Red can't lose.
BRIDGE_CHAIN = {(1, 6): RED, (3, 5): RED, (5, 4): RED, (7, 3): RED, (9, 2): RED}


def test_returns_a_bool_and_leaves_cells_unchanged():
    cells = flat({(5, 5): RED, (4, 4): BLUE})
    before = cells.copy()
    result = bridge_rollout(cells, BLUE)
    assert isinstance(result, bool)
    assert cells == before

# TODO: inverse of these 2 tests
def test_full_red_column_always_wins():
    cells = flat({(x, 5): RED for x in range(SIZE)})
    assert all(bridge_rollout(cells, BLUE) for _ in range(20))


def test_full_blue_row_always_loses():
    cells = flat({(5, y): BLUE for y in range(SIZE)})
    assert not any(bridge_rollout(cells, RED) for _ in range(20))


def test_bridge_chain_almost_always_wins_with_bridge_saving():
    random.seed(0)
    cells = flat(BRIDGE_CHAIN)
    # Blue moves first, so it gets every chance to cut in. Not quite 100%:
    # Red's own random stones occasionally create a second bridge sharing a
    # gap cell with the chain, and one Blue move then threatens both;
    # save_bridge saves whichever it finds first. Measured: ~99.9%.
    wins = sum(bridge_rollout(cells, BLUE) for _ in range(500))
    assert wins >= 490


def test_plain_rollout_loses_the_same_chain_sometimes():
    # This is the whole point: plain random rollouts undervalue bridge chains.
    random.seed(0)
    board = FastBoard()
    board.cells = flat(BRIDGE_CHAIN)
    plain_wins = sum(board.rollout(BLUE) for _ in range(200))
    assert plain_wins < 200