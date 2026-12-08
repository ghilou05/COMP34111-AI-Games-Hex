import math
import random
import time

from agents.Group018.search.fastboard import FastBoard, RED, BLUE, SIZE
from agents.Group018 import config
from agents.Group018.knowledge.rollout import bridge_rollout


C = 1.4   # exploration constant


def other(colour):
    return BLUE if colour == RED else RED


class Node:
    def __init__(self, move, parent, mover, untried):
        self.move = move          # cell played to reach this node (None for root)
        self.parent = parent
        self.mover = mover        # colour that played `move` (None for root)
        self.children = []
        self.untried = untried    # cells not yet tried from here
        self.visits = 0
        self.wins = 0             # wins for `mover`


def uct_value(child, parent_visits):
    return child.wins / child.visits + C * math.sqrt(math.log(parent_visits) / child.visits)


def search(root_board, to_move, budget_sec):
    """Return (best cell, root visit counts) for `to_move`, within budget_sec."""
    deadline = time.perf_counter() + budget_sec
    root = Node(None, None, None, root_board.empty_cells())

    while time.perf_counter() < deadline or not root.children:     # keep going until the deadline,
        board = FastBoard()              # but always finish one iteration
        board.cells = root_board.cells.copy()
        colour = to_move
        node = root

        # 1. SELECT: go down while this node is fully expanded
        while not node.untried and node.children:
            node = max(node.children, key=lambda ch: uct_value(ch, node.visits))
            board.play(node.move, node.mover)
            colour = other(colour)

        # 2. EXPAND: try one new move from here
        if node.untried:
            move = node.untried.pop(random.randrange(len(node.untried)))
            board.play(move, colour)
            child = Node(move, node, colour, board.empty_cells())
            node.children.append(child)
            node = child
            colour = other(colour)

        # 3. SIMULATE: one random playout
        if config.USE_BRIDGE_ROLLOUT:
            red_won = bridge_rollout(board.cells, colour)
        else:
            red_won = board.rollout(colour)

        # 4. BACKPROPAGATE: walk up to the root
        winner = RED if red_won else BLUE
        while node is not None:
            node.visits += 1
            if node.mover == winner:
                node.wins += 1
            node = node.parent

    best = max(root.children, key=lambda ch: ch.visits)

    visits = [0] * SIZE * SIZE             # one slot per board cell
    for child in root.children:
        visits[child.move] = child.visits     # child.move is already a flat index
    return best.move, visits
    