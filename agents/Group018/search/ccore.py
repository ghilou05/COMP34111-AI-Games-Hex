"""ctypes wrapper for the compiled MCTS core (search/csrc/hexcore.c).

search() has the same signature and return value as mcts.search, so callers
can switch between them. AVAILABLE is False when the library is missing or
cannot load (e.g. a Linux .so on a Mac); search/__init__.py then falls back
to the pure-Python mcts.search.
"""

from __future__ import annotations

import ctypes
import os

from agents.Group018 import config
from agents.Group018.search.fastboard import SIZE

CELLS = SIZE * SIZE
F_BRIDGE, F_RAVE, F_EXTEND, F_REUSE = 1, 2, 4, 8

_HERE = os.path.dirname(os.path.abspath(__file__))
_lib = None
for _name in ("libhexcore.so", "libhexcore.local.so"):
    try:
        _lib = ctypes.CDLL(os.path.join(_HERE, _name))
        break
    except OSError:
        continue

AVAILABLE = _lib is not None
if not AVAILABLE:
    import sys
    print("Group018: libhexcore.so not built, using the slow Python MCTS "
          "(run: bash agents/Group018/build.sh)", file=sys.stderr)

_Cells = ctypes.c_int8 * CELLS
_Floats = ctypes.c_float * CELLS
_Visits = ctypes.c_int32 * CELLS
_Stats = ctypes.c_int64 * 4

if AVAILABLE:
    _lib.hc_search.restype = ctypes.c_int
    _lib.hc_search.argtypes = [
        ctypes.POINTER(ctypes.c_int8), ctypes.c_int, ctypes.c_double, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_float), ctypes.c_float, ctypes.c_float, ctypes.c_float,
        ctypes.c_double, ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int64)]
    _lib.hc_reset.argtypes = []
    _lib.hc_seed.argtypes = [ctypes.c_uint64]
    _lib.hc_red_wins.argtypes = [ctypes.POINTER(ctypes.c_int8)]
    _lib.hc_bridge_reply.argtypes = [ctypes.POINTER(ctypes.c_int8), ctypes.c_int, ctypes.c_int]
    _lib.hc_rollout.argtypes = [ctypes.POINTER(ctypes.c_int8), ctypes.c_int, ctypes.c_int, ctypes.c_int]
    _lib.hc_rollout_rate.restype = ctypes.c_double
    _lib.hc_rollout_rate.argtypes = [ctypes.POINTER(ctypes.c_int8), ctypes.c_int, ctypes.c_int, ctypes.c_double]

last_stats = {}  # iterations, nodes, extended, reused threads of the last search


def _flags(bridge=None, rave=None, extend=None, reuse=None):
    pick = lambda v, name, default: getattr(config, name, default) if v is None else v
    f = 0
    if pick(bridge, "USE_BRIDGE_ROLLOUT", True):
        f |= F_BRIDGE
    if pick(rave, "USE_RAVE", False):
        f |= F_RAVE
    if pick(extend, "USE_EXTEND_UNSTABLE", True):
        f |= F_EXTEND
    if pick(reuse, "USE_TREE_REUSE", True):
        f |= F_REUSE
    return f


def search(root_board, to_move, budget_sec, priors=None, threads=None, **flags):
    """Return (best cell, root visit counts) for to_move, like mcts.search.

    priors: optional list of CELLS floats (probability per cell) for the
    root progressive bias (#35). threads defaults to config.SEARCH_THREADS.
    """
    cells = _Cells(*root_board.cells)
    visits = _Visits()
    stats = _Stats()
    pri = _Floats(*priors) if priors is not None else None
    if threads is None:
        threads = getattr(config, "SEARCH_THREADS", 0) or min(8, os.cpu_count() or 1)
    move = _lib.hc_search(
        cells, to_move, float(budget_sec), int(threads), _flags(**flags), pri,
        getattr(config, "PRIOR_WEIGHT", 1.0), getattr(config, "UCT_C", 1.4),
        getattr(config, "RAVE_K", 500.0), getattr(config, "EXTEND_FRACTION", 0.5),
        visits, stats)
    last_stats.update(iterations=stats[0], nodes=stats[1], extended=bool(stats[2]), reused=stats[3])
    return move, list(visits)


def reset():
    """Forget the stored trees (new game in the same process)."""
    _lib.hc_reset()


def seed(value):
    _lib.hc_seed(value)


# Small helpers so the tests can check C against the Python knowledge code.
def red_wins(cells):
    return bool(_lib.hc_red_wins(_Cells(*cells)))


def bridge_reply(cells, me, cut):
    r = _lib.hc_bridge_reply(_Cells(*cells), me, cut)
    return None if r < 0 else r


def rollout(cells, to_move, bridge=False, last=-1):
    return bool(_lib.hc_rollout(_Cells(*cells), to_move, int(bridge), last))


def rollout_rate(cells, to_move, bridge=False, seconds=1.0):
    return _lib.hc_rollout_rate(_Cells(*cells), to_move, int(bridge), seconds)
