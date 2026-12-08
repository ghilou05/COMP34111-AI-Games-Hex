"""Tests for the compiled search core and the W3 search work (#28-#35).

The C tests are skipped when libhexcore.so is not built (run build.sh).
They check the C code gives the same answers as the Python code it replaces.
"""

import random

import pytest

from agents.Group018 import config
from agents.Group018.knowledge.bridges import save_bridge
from agents.Group018.knowledge.grid import BLUE, EMPTY, RED, has_won
from agents.Group018.search import ccore, search
from agents.Group018.search.fastboard import FastBoard, index
from agents.Group018.search.mcts import search as py_search
from agents.Group018.search.timeman import TimeManager

needs_c = pytest.mark.skipif(not ccore.AVAILABLE, reason="libhexcore.so not built")
N = 11


def random_cells(rng, fill):
    return [rng.choice([RED, BLUE]) if rng.random() < fill else EMPTY for _ in range(N * N)]


def grid_of(cells):
    return [cells[x * N:(x + 1) * N] for x in range(N)]


@needs_c
def test_red_wins_matches_python():
    rng = random.Random(1)
    for _ in range(3000):
        cells = random_cells(rng, rng.random())
        assert ccore.red_wins(cells) == has_won(grid_of(cells), RED)


@needs_c
def test_bridge_reply_matches_save_bridge():
    rng = random.Random(2)
    checked = 0
    for _ in range(4000):
        cells = random_cells(rng, rng.uniform(0.2, 0.7))
        cut = rng.choice([i for i, c in enumerate(cells) if c != EMPTY] or [0])
        if cells[cut] == EMPTY:
            continue
        me = BLUE if cells[cut] == RED else RED
        want = save_bridge(grid_of(cells), me, divmod(cut, N))
        got = ccore.bridge_reply(cells, me, cut)
        assert got == (None if want is None else index(*want))
        checked += want is not None
    assert checked > 100  # the test really exercised saves


@needs_c
def test_plain_rollout_win_rate_matches_python():
    rng = random.Random(3)
    cells = random_cells(rng, 0.25)
    fb = FastBoard()
    fb.cells = cells
    n = 6000
    c = sum(ccore.rollout(cells, RED) for _ in range(n)) / n
    p = sum(fb.rollout(RED) for _ in range(n)) / n
    assert abs(c - p) < 0.04


@needs_c
@pytest.mark.parametrize("threads", [1, 4])
def test_search_finds_the_winning_cell(threads):
    # Red has column 5 down to row 9; Blue has row 10 except (10, 5).
    # Whoever takes (10, 5) wins, and it is Red's turn.
    fb = FastBoard()
    for x in range(10):
        fb.cells[index(x, 5)] = RED
    for y in range(N):
        if y != 5:
            fb.cells[index(10, y)] = BLUE
    ccore.reset()
    move, visits = ccore.search(fb, RED, 0.3, threads=threads, reuse=False)
    assert move == index(10, 5)
    assert sum(visits) == ccore.last_stats["iterations"] or ccore.last_stats["extended"]


@needs_c
def test_search_visits_are_legal_and_counted():
    fb = FastBoard()
    fb.cells[index(5, 5)] = RED
    ccore.reset()
    move, visits = ccore.search(fb, BLUE, 0.2, threads=2, reuse=False)
    assert fb.cells[move] == EMPTY
    assert visits[index(5, 5)] == 0
    assert sum(visits) > 1000
    assert visits[move] == max(visits)


@needs_c
def test_tree_reuse_after_two_moves():
    fb = FastBoard()
    ccore.reset()
    m1, _ = ccore.search(fb, RED, 0.2, threads=2, reuse=True)
    fb.cells[m1] = RED
    reply = next(i for i in range(N * N) if fb.cells[i] == EMPTY)
    fb.cells[reply] = BLUE
    ccore.search(fb, RED, 0.1, threads=2, reuse=True)
    assert ccore.last_stats["reused"] >= 1
    fb.cells[next(i for i in range(N * N) if fb.cells[i] == EMPTY)] = RED  # a 3rd stone: no reuse
    ccore.search(fb, RED, 0.05, threads=2, reuse=True)
    assert ccore.last_stats["reused"] == 0


@needs_c
def test_rave_and_priors_run():
    fb = FastBoard()
    priors = [0.0] * (N * N)
    priors[index(5, 5)] = 1.0
    ccore.reset()
    move, visits = ccore.search(fb, RED, 0.2, priors=priors, threads=1, rave=True, reuse=False)
    assert visits[index(5, 5)] > 0
    assert fb.cells[move] == EMPTY


def test_python_fallback_still_works(monkeypatch):
    monkeypatch.setattr(config, "USE_C_CORE", False)
    fb = FastBoard()
    move, visits = search(fb, RED, 0.1)
    assert fb.cells[move] == EMPTY and sum(visits) > 0
    assert py_search(fb, RED, 0.05)[0] is not None


def test_time_manager_budget():
    tm = TimeManager()
    assert tm.budget(121, cap=1.0) == 1.0           # plenty of time: the cap
    tm.record(270.0)                                # 10 s left after the reserve
    b = tm.budget(100, cap=1.0)
    assert 0.05 <= b < 1.0 and b == pytest.approx(10 / 50)
    tm.record(100.0)                                # over: minimum, never negative
    assert tm.budget(50, cap=1.0) == 0.05
