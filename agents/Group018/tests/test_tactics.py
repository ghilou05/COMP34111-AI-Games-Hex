"""
Tests for knowledge/tactics.py.
Run from the repo root:
    python3 -m pytest agents/Group018/tests
"""

# TODO: Change assert syntax from assert x -> assert x, True for readability purposes

from dataclasses import dataclass

from src.Colour import Colour

from agents.Group018.knowledge.grid import BLUE, EMPTY, RED, has_won
from agents.Group018.knowledge.tactics import find_tactical_cell, tactical_move

SIZE = 11

def empty_grid(size=SIZE):
    return [[EMPTY] * size for _ in range(size)]

# TODO: either refactor full_red_column_wins to generate the board in function, or create a blue_row_one_short function and use that in the test instead

def red_column_one_short():
    """
    Red pieces down column 5 from row 0 to row 9: 
    one piece from winning.
    """
    g = empty_grid()
    for x in range(10):
        g[x][5] = RED
    return g


# TESTS FOR has_won

def test_empty_board_nobody_has_won():
    g = empty_grid()
    assert not has_won(g, RED)
    assert not has_won(g, BLUE)

def test_full_red_column_wins():
    g = red_column_one_short()
    g[10][5] = RED
    assert has_won(g, RED)
    assert not has_won(g, BLUE)

def test_full_blue_row_wins():
    g = empty_grid()
    for y in range(SIZE):
        g[3][y] = BLUE
    assert has_won(g, BLUE)
    assert not has_won(g, RED)

# Do these next two tests actually make any sense?
def test_diagonal_chain_uses_hex_neighbours():
    # (x, y) -> (x+1, y-1) is a hex neighbour, so this zig-zag connects
    g = empty_grid(3)
    g[0][2] = RED
    g[1][1] = RED
    g[2][0] = RED
    assert has_won(g, RED)


def test_wrong_diagonal_is_not_connected():
    # (x, y) -> (x+1, y+1) is a hex neighbour, so this zig-zag connects.
    g = empty_grid(3)
    g[0][0] = RED
    g[1][1] = RED
    g[2][2] = RED
    assert not has_won(g, RED)


# Tests for find_tactical_call


# TODO: make a test for blue_wins_in_one too
def test_red_wins_in_one():
    g = red_column_one_short()
    # (9, 5) touches both (10, 4) and (10,5) so either wins
    assert find_tactical_cell(g, RED) in {(10, 4), (10, 5)}

def test_blue_blocks_the_only_threat():
    g = red_column_one_short()
    g[10][4] = BLUE # So that blue already covers one of Red's two winning cells
    assert find_tactical_cell(g, BLUE) == (10, 5)

# TODO: we so need a better name for this bro
def test_nothing_urgent_returns_none():
    g = empty_grid()
    g[5][5] = RED
    g[3][3] = BLUE
    assert find_tactical_cell(g, RED) is None
    assert find_tactical_cell(g, BLUE) is None

def test_grid_is_left_unchanged():
    g = red_column_one_short()
    before = [row[:] for row in g]
    find_tactical_cell(g, BLUE)
    assert g == before

# TESTS FOR tactical_move (BoardState in, Move out)

@dataclass
class FakeTile:
    colour: object

@dataclass
class FakeBoard:
    tiles: list

@dataclass
class FakeState:
    """
    Stands in for core.BoardState: 
    only .board.tiles and .to_play are used
    """
    board: FakeBoard
    to_play: Colour

# TODO: Implement some tests to ensure that it returns the correct move in certain scenarios

def state_from_grid(g, to_play):
    to_colour = {EMPTY: None, RED: Colour.RED, BLUE: Colour.BLUE}
    tiles = [[FakeTile(to_colour[v]) for v in row] for row in g]
    return FakeState(FakeBoard(tiles), to_play)

def test_tactical_move_returns_a_move():
    state = state_from_grid(red_column_one_short(), Colour.RED)
    move = tactical_move(state)
    assert (move.x, move.y) in {(10, 4), (10, 5)}

# TODO: should we also have one for blocks as red?
def test_tactical_move_blocks_as_blue():
    g = red_column_one_short()
    g[10][4] = BLUE
    move = tactical_move(state_from_grid(g, Colour.BLUE))
    assert (move.x, move.y) == (10, 5)

def test_tactical_move_none_when_quiet():
    assert tactical_move(state_from_grid(empty_grid(), Colour.RED)) is None



