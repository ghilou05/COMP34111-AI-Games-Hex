"""Tests for knowledge/evaluate.py. Run from the repo root:  python3 -m pytest agents/Group018/tests"""

from dataclasses import dataclass

from src.Colour import Colour

from agents.Group018.knowledge.evaluate import INF, WIN_SCORE, distance, evaluate, score_grid
from agents.Group018.knowledge.grid import BLUE, EMPTY, RED

SIZE = 11


def empty_grid(size=SIZE):
    return [[EMPTY] * size for _ in range(size)]


# ---- distance ----------------------------------------------------------------

def test_empty_board_needs_a_full_line():
    g = empty_grid()
    assert distance(g, RED) == 11
    assert distance(g, BLUE) == 11


def test_own_stones_are_free():
    g = empty_grid()
    for x in range(5):
        g[x][5] = RED            # rows 0-4 already Red
    assert distance(g, RED) == 6


def test_one_short_is_distance_one():
    g = empty_grid()
    for x in range(10):
        g[x][5] = RED
    assert distance(g, RED) == 1


def test_connected_is_distance_zero():
    g = empty_grid()
    for x in range(SIZE):
        g[x][5] = RED
    assert distance(g, RED) == 0


def test_complete_wall_means_inf():
    g = empty_grid()
    for y in range(SIZE):
        g[5][y] = BLUE           # Blue row: Red can never get through
    assert distance(g, RED) == INF


def test_route_goes_around_opponent_stones():
    g = empty_grid()
    for y in range(10):
        g[5][y] = BLUE           # gap only at (5, 10)
    for x in range(5):
        g[x][5] = RED            # Red's head start is in the wrong column
    # Going via its stones, Red must walk sideways (4,6)..(4,10) to reach the
    # gap: 5 + 1 + 5 = 11. That's no better than the empty right-hand column,
    # so the wall cancels out Red's 5 free stones.
    assert distance(g, RED) == 11


def test_uses_hex_diagonal():
    # (0,2) -> (1,1) -> (2,0) is a connected line on a hex board.
    g = empty_grid(3)
    g[0][2] = RED
    g[1][1] = RED
    assert distance(g, RED) == 1


def test_grid_is_left_unchanged():
    g = empty_grid()
    g[3][3] = RED
    g[4][4] = BLUE
    before = [row[:] for row in g]
    distance(g, RED)
    distance(g, BLUE)
    assert g == before


# ---- score ---------------------------------------------------------------------

def test_empty_board_is_level():
    assert score_grid(empty_grid(), RED) == 0


def test_one_stone_ahead():
    g = empty_grid()
    g[5][5] = RED                 # Red needs 10, Blue can walk round it: still 11
    assert score_grid(g, RED) == 1
    assert score_grid(g, BLUE) == -1


def test_score_flips_sign_between_players():
    g = empty_grid()
    g[2][3] = RED
    g[6][7] = RED
    g[4][4] = BLUE
    assert score_grid(g, RED) == -score_grid(g, BLUE)


def test_won_and_lost_positions():
    g = empty_grid()
    for x in range(SIZE):
        g[x][5] = RED
    assert score_grid(g, RED) == WIN_SCORE
    assert score_grid(g, BLUE) == -WIN_SCORE


# ---- evaluate (BoardState in, float out) -----------------------------------------

@dataclass
class FakeTile:
    colour: object


@dataclass
class FakeBoard:
    tiles: list


@dataclass
class FakeState:
    board: FakeBoard
    to_play: Colour


def state_from_grid(g, to_play):
    to_colour = {EMPTY: None, RED: Colour.RED, BLUE: Colour.BLUE}
    return FakeState(FakeBoard([[FakeTile(to_colour[v]) for v in row] for row in g]), to_play)


def test_evaluate_uses_to_play():
    g = empty_grid()
    g[5][5] = RED
    assert evaluate(state_from_grid(g, Colour.RED)) == 1.0
    assert evaluate(state_from_grid(g, Colour.BLUE)) == -1.0