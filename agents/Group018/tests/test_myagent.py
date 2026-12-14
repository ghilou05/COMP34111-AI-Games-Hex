"""Tests for MyAgent.py. Run from the repo root:  python3 -m pytest agents/Group018/tests"""

import pytest

from agents.Group018 import config
from agents.Group018.MyAgent import MyAgent
from src.Board import Board
from src.Colour import Colour
from src.Move import Move


def fast(agent):
    agent.move_seconds = 0.05     # keep tests quick
    return agent


def test_turn_1_plays_the_opening():
    m = fast(MyAgent(Colour.RED)).make_move(1, Board(11), None)
    assert (m.x, m.y) != (-1, -1)
    assert 0 <= m.x < 11 and 0 <= m.y < 11


def test_turn_2_swaps_a_central_first_move():
    b = Board(11)
    b.set_tile_colour(5, 5, Colour.RED)
    m = fast(MyAgent(Colour.BLUE)).make_move(2, b, Move(5, 5))
    assert (m.x, m.y) == (-1, -1)


def test_turn_2_no_swap_then_searches_a_legal_move():
    b = Board(11)
    b.set_tile_colour(0, 0, Colour.RED)
    m = fast(MyAgent(Colour.BLUE)).make_move(2, b, Move(0, 0))
    assert (m.x, m.y) != (-1, -1)
    assert b.tiles[m.x][m.y].colour is None


def test_takes_the_win():
    b = Board(11)
    for x in range(10):
        b.set_tile_colour(x, 5, Colour.RED)
    m = fast(MyAgent(Colour.RED)).make_move(21, b, Move(0, 0))
    assert (m.x, m.y) in {(10, 4), (10, 5)}


def test_mid_game_move_is_legal():
    b = Board(11)
    b.set_tile_colour(3, 3, Colour.RED)
    b.set_tile_colour(4, 4, Colour.BLUE)
    b.set_tile_colour(6, 2, Colour.RED)
    m = fast(MyAgent(Colour.BLUE)).make_move(4, b, Move(6, 2))
    assert b.tiles[m.x][m.y].colour is None


def test_bridge_rollouts_are_on():
    assert config.USE_BRIDGE_ROLLOUT is True


@pytest.mark.parametrize("bridges", [True, False])
def test_legal_move_with_either_rollout(bridges, monkeypatch):
    monkeypatch.setattr(config, "USE_BRIDGE_ROLLOUT", bridges)
    b = Board(11)
    b.set_tile_colour(5, 5, Colour.BLUE)
    m = fast(MyAgent(Colour.RED)).make_move(3, b, Move(5, 5))
    assert b.tiles[m.x][m.y].colour is None

def test_error_falls_back_to_the_python_search(monkeypatch):
    import agents.Group018.MyAgent as agent_module

    def broken(*args, **kwargs):
        raise RuntimeError("search broke")

    called = []
    real = agent_module.py_search

    def spy(*args, **kwargs):
        called.append(True)
        return real(*args, **kwargs)

    monkeypatch.setattr(agent_module, "best_move", broken)
    monkeypatch.setattr(agent_module, "py_search", spy)
    monkeypatch.setattr(agent_module, "FALLBACK_SECONDS", 0.05)
    b = Board(11)
    b.set_tile_colour(5, 5, Colour.BLUE)
    m = fast(MyAgent(Colour.RED)).make_move(3, b, Move(5, 5))
    assert called
    assert b.tiles[m.x][m.y].colour is None


def test_random_move_if_the_fallback_also_fails(monkeypatch):
    import agents.Group018.MyAgent as agent_module

    def broken(*args, **kwargs):
        raise RuntimeError("broke")

    monkeypatch.setattr(agent_module, "best_move", broken)
    monkeypatch.setattr(agent_module, "py_search", broken)
    b = Board(11)
    b.set_tile_colour(5, 5, Colour.BLUE)
    m = fast(MyAgent(Colour.RED)).make_move(3, b, Move(5, 5))
    assert b.tiles[m.x][m.y].colour is None
