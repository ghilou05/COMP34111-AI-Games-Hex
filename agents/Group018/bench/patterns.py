"""Pattern keys for the MoHex-style priors (#38). Must match pattern_key in
search/csrc/hexcore.c (tests check this).

A cell's pattern is its 6 neighbours, seen by the player about to move:
0 empty, 1 mine, 2 theirs, 3 my edge (off the board on my axis), 4 their
edge. Blue reads the board transposed, so one table serves both colours; a
pattern and its 180-degree rotation share a key. `local` is 1 when the cell
touches the opponent's last move (MoHex keeps local and global weights apart).
"""

from __future__ import annotations

SIZE = 11
RED, BLUE, EMPTY = 1, 2, 0
DX = [-1, -1, 0, 1, 1, 0]
DY = [0, 1, 1, 0, -1, -1]
NPAT = 5 ** 6


def pattern_key(cells, cell, me):
    x, y = divmod(cell, SIZE)
    v = []
    for k in range(6):
        d = k if me == RED else 5 - k
        nx, ny = x + DX[d], y + DY[d]
        if 0 <= nx < SIZE and 0 <= ny < SIZE:
            s = cells[nx * SIZE + ny]
            v.append(0 if s == EMPTY else (1 if s == me else 2))
        else:
            mine = (nx < 0 or nx >= SIZE) if me == RED else (ny < 0 or ny >= SIZE)
            v.append(3 if mine else 4)
    a = b = 0
    for k in range(6):
        a = a * 5 + v[k]
        b = b * 5 + v[(k + 3) % 6]
    return min(a, b)


def is_local(cell, last):
    if last is None or last < 0:
        return 0
    x, y = divmod(cell, SIZE)
    lx, ly = divmod(last, SIZE)
    return int((lx - x, ly - y) in list(zip(DX, DY)))
