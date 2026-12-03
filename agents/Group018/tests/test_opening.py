"""
Tests for knowledge/opening.py. Run from the repo root:
    python3 -m pytest agents/Group018/tests
"""

from dataclasses import dataclass

import pytest

from src.Move import Move

# TODO: why can't I do import *
from agents.Group018.knowledge.opening import (
    edge_distance,
    opening_move,
    opening_or_swap,
    should_swap,
)


@dataclass
class FakeState:
    """
    Only .size is used by opening.py
    """
    size: int = 11


def is_swap(move):
    return move is not None and move.x == -1 and move.y == -1


# Testing edge distance

@pytest.mark.parametrize("x, y, expected", [
    (0, 0, 0), (0, 5, 0), (10, 10, 0), (1, 5, 1), (5, 5, 5), (3, 8, 2),
])
def test_edge_distance(x, y, expected):
    assert edge_distance(x, y, 11) == expected


# Testing opening

def test_opening_is_on_the_board_and_not_the_centre():
    m = opening_move(FakeState())
    assert 0 <= m.x < 11 and 0 <= m.y < 11
    assert (m.x, m.y) != (5, 5)


def test_opening_fits_small_boards():
    m = opening_move(FakeState(size=2))
    assert 0 <= m.x < 2 and 0 <= m.y < 2


# Testing swap decision

def test_swap_centre():
    assert should_swap(FakeState(), Move(5, 5))

 
def test_no_swap_edge_or_corner():
    assert not should_swap(FakeState(), Move(0, 0))
    assert not should_swap(FakeState(), Move(0, 6))
    assert not should_swap(FakeState(), Move(1, 4))
 
 
# ---- opening_or_swap: the safety rules -------------------------------------------
 
def test_turn_1_plays_the_opening():
    m = opening_or_swap(FakeState(), 1, None)
    assert m is not None and not is_swap(m)
 
 
def test_turn_2_swaps_a_strong_first_move():
    assert is_swap(opening_or_swap(FakeState(), 2, Move(5, 5)))
 
 
def test_turn_2_keeps_colour_after_a_weak_first_move():
    assert opening_or_swap(FakeState(), 2, Move(0, 0)) is None
 
 
@pytest.mark.parametrize("turn", [3, 4, 5, 20])
def test_never_swaps_after_turn_2(turn):
    # Even with a "central" last move, later turns must never return a swap.
    assert opening_or_swap(FakeState(), turn, Move(5, 5)) is None
 
 
def test_turn_3_after_opponent_swapped():
    # If the opponent swapped, we're now Blue on turn 3 and opp_move is (-1, -1).
    assert opening_or_swap(FakeState(), 3, Move(-1, -1)) is None