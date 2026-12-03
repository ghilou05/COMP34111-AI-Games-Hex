"""Position evaluation: who is closer to connecting, and by how much?

For each player we work out the fewest extra stones they need to join their
two edges (their "distance"). My own stones are free, empty cells cost 1,
and the opponent's stones are walls.

    score = opponent's distance - my distance

Positive means I'm ahead, negative means I'm behind, 0 means level.

Used by the time manager (think longer when the score is close to 0) and
optionally by the search as a hint. It's ~1 ms, so call it once per move,
never inside rollouts.

Later upgrade: two-distance (score each cell by its SECOND-best neighbour,
because the opponent can always block the best one). Get this version
working and tested first.
"""

from __future__ import annotations

from collections import deque

from agents.Group018.knowledge.grid import EMPTY, RED, my_colour, neighbours, other, to_grid

INF = 10**9          # "can't connect at all" (the opponent's wall is complete)
WIN_SCORE = 100.0    # score for an already-won (or already-lost) position


def distance(grid: list[list[int]], colour: int) -> int:
    """Fewest empty cells `colour` must still fill to connect its two edges.

    0 means already connected; INF means completely blocked.

    This is a shortest-path search (0-1 BFS). Think of each cell as having a
    price to step on: my stone = 0, empty = 1, opponent's stone = can't step.
    We find the cheapest walk from my starting edge to my finishing edge.
    """
    size = len(grid)

    def cost(x: int, y: int) -> int:
        """Price of stepping onto (x, y). Handles every kind of cell."""
        if grid[x][y] == colour:
            return 0        # my stone: free
        if grid[x][y] == EMPTY:
            return 1        # empty: I'd need to place a stone here
        return INF          # opponent's stone: a wall, never steppable

    def at_finish(x: int, y: int) -> bool:
        return x == size - 1 if colour == RED else y == size - 1

    # best[x][y] = cheapest price found so far to reach (x, y) from the start edge
    best = [[INF] * size for _ in range(size)]
    queue = deque()

    def visit(x: int, y: int, price: int, step_cost: int) -> None:
        """Record a cheaper price for (x, y) and queue it, if it really is cheaper.

        Walls cost INF, so their price is never below INF and they're never
        queued. No separate wall check is needed anywhere.
        """
        if step_cost == INF or price >= best[x][y]:
            return
        best[x][y] = price
        if step_cost == 0:
            queue.appendleft((x, y))   # free step: explore it first
        else:
            queue.append((x, y))       # costs a stone: explore later

    # Start: every cell on my starting edge, priced at its own cost.
    start = [(0, y) for y in range(size)] if colour == RED else [(x, 0) for x in range(size)]
    for x, y in start:
        c = cost(x, y)
        visit(x, y, c, c)

    while queue:
        x, y = queue.popleft()
        d = best[x][y]
        if at_finish(x, y):
            # The deque hands out cells cheapest-first, so the first finish
            # cell we pop is the cheapest possible.
            return d
        for nx, ny in neighbours(x, y, size):
            c = cost(nx, ny)
            visit(nx, ny, d + c, c)
    return INF


def score_grid(grid: list[list[int]], me: int) -> float:
    """Opponent's distance minus mine, from `me`'s point of view."""
    mine = distance(grid, me)
    theirs = distance(grid, other(me))
    if mine == 0 or theirs == INF:
        return WIN_SCORE
    if theirs == 0 or mine == INF:
        return -WIN_SCORE
    return float(theirs - mine)


def evaluate(state) -> float:
    """Contract function: BoardState -> score from to_play's point of view."""
    return score_grid(to_grid(state), my_colour(state))