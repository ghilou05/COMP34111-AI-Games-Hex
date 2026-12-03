"""Tests for knowledge/bridges.py. Run from the repo root:  python3 -m pytest agents/Group018/tests"""

import pytest

# TODO: surely this can be import *, is there anything in those files that we're not importing?
from agents.Group018.knowledge.bridges import BRIDGES, edge_carriers, save_bridge
from agents.Group018.knowledge.grid import BLUE, DIRS, EMPTY, RED

SIZE = 11


def empty_grid(size=SIZE):
    return [[EMPTY] * size for _ in range(size)]


# ---- the BRIDGES table itself is geometrically right ---------------------

@pytest.mark.parametrize("partner, c1, c2", BRIDGES)
def test_bridge_table_shape(partner, c1, c2):
    # A and B don't touch, and both carrier cells touch both A (at 0,0) and B.
    assert partner not in DIRS
    for c in (c1, c2):
        assert c in DIRS                                          # touches A
        assert (partner[0] - c[0], partner[1] - c[1]) in DIRS     # touches B
    assert (c2[0] - c1[0], c2[1] - c1[1]) in DIRS                 # carriers touch each other


# ---- stone-to-stone bridges, all six directions --------------------------

@pytest.mark.parametrize("partner, c1, c2", BRIDGES)
def test_cut_either_carrier_and_get_the_other(partner, c1, c2):
    ax, ay = 5, 5  # middle of the board, so every direction fits
    cell1, cell2 = (ax + c1[0], ay + c1[1]), (ax + c2[0], ay + c2[1])
    for cut, expected in ((cell1, cell2), (cell2, cell1)):
        g = empty_grid()
        g[ax][ay] = RED
        g[ax + partner[0]][ay + partner[1]] = RED
        g[cut[0]][cut[1]] = BLUE  # Blue cuts into the bridge
        assert save_bridge(g, RED, cut) == expected


def test_works_for_blue_too():
    g = empty_grid()
    g[5][5] = BLUE
    g[6][6] = BLUE        # bridge (1, 1): carriers (5, 6) and (6, 5)
    g[5][6] = RED
    assert save_bridge(g, BLUE, (5, 6)) == (6, 5)


def test_bridge_already_broken_returns_none():
    g = empty_grid()
    g[3][5] = RED
    g[5][4] = RED         # vertical bridge: carriers (4, 5) and (4, 4)
    g[4][4] = BLUE        # Blue took one carrier earlier, Red didn't answer
    g[4][5] = BLUE        # now Blue takes the other
    assert save_bridge(g, RED, (4, 5)) is None


def test_stones_already_joined_returns_none():
    g = empty_grid()
    g[3][5] = RED
    g[5][4] = RED
    g[4][4] = RED         # Red already filled one carrier: connected for real
    g[4][5] = BLUE
    assert save_bridge(g, RED, (4, 5)) is None


def test_move_far_from_my_stones_returns_none():
    g = empty_grid()
    g[3][5] = RED
    g[5][4] = RED
    g[9][9] = BLUE
    assert save_bridge(g, RED, (9, 9)) is None


def test_opponent_partner_is_not_a_bridge():
    g = empty_grid()
    g[3][5] = RED
    g[5][4] = BLUE        # "partner" is Blue's stone, so no Red bridge
    g[4][5] = BLUE
    assert save_bridge(g, RED, (4, 5)) is None


def test_corner_does_not_crash():
    g = empty_grid()
    g[0][0] = RED
    g[0][1] = BLUE
    save_bridge(g, RED, (0, 1))  # just must not raise


# ---- edge bridges ----------------------------------------------------------

def test_red_top_edge():
    g = empty_grid()
    g[1][4] = RED         # second row: edge cells (0, 4) and (0, 5)
    g[0][4] = BLUE
    assert save_bridge(g, RED, (0, 4)) == (0, 5)


def test_red_bottom_edge():
    g = empty_grid()
    g[9][4] = RED         # second row from bottom: edge cells (10, 4) and (10, 3)
    g[10][3] = BLUE
    assert save_bridge(g, RED, (10, 3)) == (10, 4)


def test_blue_left_edge():
    g = empty_grid()
    g[4][1] = BLUE        # second column: edge cells (4, 0) and (5, 0)
    g[5][0] = RED
    assert save_bridge(g, BLUE, (5, 0)) == (4, 0)


def test_blue_right_edge():
    g = empty_grid()
    g[4][9] = BLUE        # second column from right: edge cells (4, 10) and (3, 10)
    g[4][10] = RED
    assert save_bridge(g, BLUE, (4, 10)) == (3, 10)

# TODO: could we also do a test_blue_has_no_edge_bridge_on_reds_edge
def test_red_has_no_edge_bridge_on_blues_edge():
    g = empty_grid()
    g[4][1] = RED         # near the LEFT edge, which isn't Red's edge
    g[5][0] = BLUE
    assert save_bridge(g, RED, (5, 0)) is None


def test_corner_edge_bridge_is_not_real():
    # Red at (1, 10): edge cells would be (0, 10) and (0, 11), but (0, 11) is off the board.
    assert edge_carriers(1, 10, RED, SIZE) == []


@pytest.mark.parametrize("x, y, colour", [(1, 4, RED), (9, 4, RED), (4, 1, BLUE), (4, 9, BLUE)])
def test_edge_carriers_are_real_neighbours(x, y, colour):
    for c1, c2 in edge_carriers(x, y, colour, SIZE):
        for cx, cy in (c1, c2):
            assert (cx - x, cy - y) in DIRS