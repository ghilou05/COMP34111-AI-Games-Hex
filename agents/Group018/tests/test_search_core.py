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


# ---- MoHex-style search and pattern priors (#38) ----

@needs_c
def test_pattern_key_matches_python():
    from agents.Group018.bench.patterns import pattern_key
    rng = random.Random(7)
    for _ in range(3000):
        cells = random_cells(rng, rng.random())
        cell, me = rng.randrange(N * N), rng.choice([RED, BLUE])
        assert ccore.pattern_key(cells, cell, me) == pattern_key(cells, cell, me)


def test_pattern_key_symmetries():
    from agents.Group018.bench.patterns import pattern_key
    rng = random.Random(8)
    for _ in range(500):
        cells = random_cells(rng, 0.5)
        c = rng.randrange(N * N)
        # Blue on the transposed board with colours swapped = Red on the original
        swap = {EMPTY: EMPTY, RED: BLUE, BLUE: RED}
        t = [swap[cells[y * N + x]] for x in range(N) for y in range(N)]
        x, y = divmod(c, N)
        assert pattern_key(cells, c, RED) == pattern_key(t, y * N + x, BLUE)
        # 180-degree rotation
        r = cells[::-1]
        assert pattern_key(cells, c, RED) == pattern_key(r, N * N - 1 - c, RED)


@needs_c
@pytest.mark.parametrize("threads", [1, 2])
def test_mohex_search_finds_the_winning_cell(threads):
    fb = FastBoard()
    for x in range(10):
        fb.cells[index(x, 5)] = RED
    for y in range(N):
        if y != 5:
            fb.cells[index(10, y)] = BLUE
    ccore.reset()
    move, visits = ccore.search(fb, RED, 0.3, threads=threads, reuse=False, mohex=True)
    assert move == index(10, 5)


@needs_c
def test_mohex_tree_reuse():
    fb = FastBoard()
    ccore.reset()
    m1, _ = ccore.search(fb, RED, 0.2, threads=1, reuse=True, mohex=True)
    fb.cells[m1] = RED
    fb.cells[next(i for i in range(N * N) if fb.cells[i] == EMPTY)] = BLUE
    ccore.search(fb, RED, 0.1, threads=1, reuse=True, mohex=True)
    assert ccore.last_stats["reused"] == 1


def test_mm_training_prefers_the_played_pattern():
    from agents.Group018.bench.train_patterns import train
    a, b = (0, 1), (0, 2)
    positions = [(a, [a, b, b])] * 30 + [(b, [a, b, b])] * 5
    gamma, _ = train(positions, iters=50, prior=1.0)
    assert gamma[a] > 3 * gamma[b]


# ---- opening book ----

def test_book_lookup(tmp_path, monkeypatch):
    import json
    from agents.Group018.search import book
    cells = [EMPTY] * (N * N)
    cells[index(1, 2)] = RED
    cells[index(5, 5)] = BLUE
    path = tmp_path / "book.json"
    path.write_text(json.dumps({book.key(cells, RED): index(3, 3)}))
    book.load(str(path))
    assert book.lookup(cells, RED) == index(3, 3)
    assert book.lookup(cells, BLUE) is None                 # other side to move
    cells[index(3, 3)] = BLUE
    assert book.lookup(cells, RED) is None                  # book cell taken: ignore
    monkeypatch.setattr(config, "USE_BOOK", False)
    cells[index(3, 3)] = EMPTY
    assert book.lookup(cells, RED) is None
    book.load("/nonexistent")


@needs_c
def test_make_book_positions_and_one_entry(tmp_path):
    from agents.Group018.bench import make_book
    from agents.Group018.search import book
    pos = make_book.positions()
    assert 120 <= len(pos) <= 120 + 121
    out = tmp_path / "b.json"
    make_book.main(["--budget", "0.05", "--threads", "1", "--limit", "2", "--out", str(out)])
    book.load(str(out))
    fb, to_move = pos[0]
    assert book.lookup(fb.cells, to_move) is not None
    book.load("/nonexistent")


def test_phase_time_budget():
    from agents.Group018.search.timeman import phase_weight
    tm = TimeManager()
    # empty board: 280 s / 60.5 moves * 0.5 (opening)
    assert tm.budget(121, cap=7.0, phases=True) == pytest.approx(280 / 60.5 * 0.5)
    # middlegame gets more than the flat share, capped
    assert tm.budget(60, cap=7.0, phases=True) == pytest.approx(min(7.0, 280 / 30 * 1.6))
    assert phase_weight(10) == 0.6
    assert tm.budget(60, cap=7.0) == pytest.approx(min(7.0, 280 / 30))


# ---- neural network in the C search ----

@needs_c
def test_c_network_matches_pytorch(tmp_path):
    torch = pytest.importorskip("torch")
    from agents.Group018.search import export_net
    from agents.Group018.search.netref import HexNet, canonical_cell, encode
    torch.manual_seed(0)
    net = HexNet(blocks=2, filters=16, value_hidden=16)
    for m in net.modules():          # non-trivial BatchNorm statistics
        if isinstance(m, torch.nn.BatchNorm2d):
            m.running_mean.uniform_(-0.5, 0.5)
            m.running_var.uniform_(0.5, 2.0)
            m.weight.data.uniform_(0.5, 1.5)
            m.bias.data.uniform_(-0.2, 0.2)
    net.eval()
    path = export_net.export(net, str(tmp_path / "net.bin"))
    assert ccore.load_net(path, threshold=64)
    rng = random.Random(9)
    for _ in range(20):
        cells = random_cells(rng, rng.random() * 0.8)
        for to_move in (RED, BLUE):
            with torch.no_grad():
                p, v = net(encode(cells, to_move).unsqueeze(0))
            got = ccore.net_eval(cells, to_move)
            assert got is not None
            logits, value = got
            for cell in range(N * N):
                assert abs(logits[cell] - p[0, canonical_cell(cell, to_move)].item()) < 1e-3
            assert abs(value - v.item()) < 1e-4
    # the search runs with the network on and still finds the forced win
    fb = FastBoard()
    for x in range(10):
        fb.cells[index(x, 5)] = RED
    for y in range(N):
        if y != 5:
            fb.cells[index(10, y)] = BLUE
    ccore.reset()
    move, _ = ccore.search(fb, RED, 0.3, threads=2, reuse=False, mohex=True, net=True)
    assert move == index(10, 5)
    # value head blended in: the search still runs and returns a legal move
    import agents.Group018.config as cfg
    old = cfg.NET_VALUE_WEIGHT
    try:
        for w in (0.5, 1.0):
            cfg.NET_VALUE_WEIGHT = w
            ccore.reset()
            fb2 = FastBoard()
            m, visits = ccore.search(fb2, BLUE, 0.2, threads=2, reuse=False, mohex=True, net=True)
            assert fb2.cells[m] == EMPTY and sum(visits) > 100
            assert 0.0 <= ccore.last_stats["win_rate"] <= 1.0
    finally:
        cfg.NET_VALUE_WEIGHT = old
    ccore.net_loaded = False   # leave other tests without a network


def _decided_board():
    """Red needs (10, 5) to win and it is Red's turn: one move is far ahead."""
    fb = FastBoard()
    for x in range(10):
        fb.cells[index(x, 5)] = RED
    for y in range(N):
        if y != 5:
            fb.cells[index(10, y)] = BLUE
    return fb


def _timed_search(fb, budget, monkeypatch, early, decided):
    import time
    monkeypatch.setattr(config, "USE_EARLY_STOP", early)
    monkeypatch.setattr(config, "USE_FAST_DECIDED", decided)
    ccore.reset()
    t0 = time.perf_counter()
    move, _ = ccore.search(fb, RED, budget, threads=2, reuse=False, mohex=True, extend=False)
    return move, time.perf_counter() - t0


@needs_c
@pytest.mark.parametrize("early,decided", [(True, False), (False, True)])
def test_search_stops_early_when_the_move_is_clear(monkeypatch, early, decided):
    move, took = _timed_search(_decided_board(), 1.0, monkeypatch, early, decided)
    assert move == index(10, 5)
    assert ccore.last_stats["stopped_early"]
    assert took < 0.6


@needs_c
def test_search_uses_its_time_with_stopping_off(monkeypatch):
    move, took = _timed_search(_decided_board(), 0.3, monkeypatch, False, False)
    assert move == index(10, 5)
    assert not ccore.last_stats["stopped_early"]
    assert took >= 0.29


@needs_c
def test_open_board_uses_most_of_its_time(monkeypatch):
    # Several moves are close, so the search can only stop in the last moments.
    import time
    fb = FastBoard()
    fb.cells[index(5, 5)] = RED
    monkeypatch.setattr(config, "USE_EARLY_STOP", True)
    monkeypatch.setattr(config, "USE_FAST_DECIDED", True)
    ccore.reset()
    t0 = time.perf_counter()
    ccore.search(fb, BLUE, 0.5, threads=2, reuse=False, mohex=True, extend=False)
    assert time.perf_counter() - t0 > 0.35
