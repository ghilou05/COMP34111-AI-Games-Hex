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
F_BRIDGE, F_RAVE, F_EXTEND, F_REUSE, F_MOHEX, F_NET = 1, 2, 4, 8, 16, 32
NPAT = 5 ** 6
PATTERN_FILE = None  # set below: search/patterns.txt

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
_Stats = ctypes.c_int64 * 6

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
    _lib.hc_set_mohex.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_int]
    _lib.hc_set_patterns.argtypes = [ctypes.POINTER(ctypes.c_float), ctypes.c_int]
    _lib.hc_pattern_key.argtypes = [ctypes.POINTER(ctypes.c_int8), ctypes.c_int, ctypes.c_int]
    _lib.hc_load_net.argtypes = [ctypes.c_char_p, ctypes.c_int]
    _lib.hc_set_net_value.argtypes = [ctypes.c_float]
    _lib.hc_set_stop.argtypes = [ctypes.c_int, ctypes.c_float, ctypes.c_float, ctypes.c_double, ctypes.c_int]
    _lib.hc_net_eval.argtypes = [ctypes.POINTER(ctypes.c_int8), ctypes.c_int,
                                 ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float)]

last_stats = {}  # iterations, nodes, extended, reused threads, win rate, ... of the last search


PATTERN_FILE = os.path.join(_HERE, "patterns.txt")
_mohex_params = None
_stop_params = None


def load_patterns(path=None):
    """Load pattern weights (bench/train_patterns.py output) into the C core.

    File format: one line per pattern, "local key gamma". Missing patterns
    keep weight 1. Returns how many weights were loaded (0 = none / no file).
    """
    path = path or PATTERN_FILE
    table = [1.0] * (2 * NPAT)
    n = 0
    try:
        with open(path) as f:
            for line in f:
                if not line.strip() or line.startswith("#"):
                    continue
                local, key, gamma = line.split()
                table[int(local) * NPAT + int(key)] = float(gamma)
                n += 1
    except OSError:
        pass
    _lib.hc_set_patterns((ctypes.c_float * (2 * NPAT))(*table), 2 * NPAT)
    return n


def _apply_mohex_params():
    global _mohex_params
    params = (getattr(config, "MOHEX_RAVE_INIT", 2.12), getattr(config, "MOHEX_RAVE_FINAL", 830.0),
              getattr(config, "MOHEX_FPU", 0.35), getattr(config, "MOHEX_PB", 2.47),
              getattr(config, "MOHEX_EXPAND", 10))
    if params != _mohex_params:
        _lib.hc_set_mohex(*params)
        _mohex_params = params
    _lib.hc_set_net_value(float(getattr(config, "NET_VALUE_WEIGHT", 0.0)))
    _apply_stop_params()


def _apply_stop_params():
    global _stop_params
    decided = getattr(config, "USE_FAST_DECIDED", False)
    params = (int(bool(getattr(config, "USE_EARLY_STOP", False))),
              float(getattr(config, "FAST_WIN_RATE", 0.98)) if decided else 2.0,
              float(getattr(config, "FAST_LOSS_RATE", 0.02)) if decided else -1.0,
              float(getattr(config, "STOP_MIN_FRACTION", 0.1)),
              int(getattr(config, "STOP_MIN_VISITS", 2000)))
    if params != _stop_params:
        _lib.hc_set_stop(*params)
        _stop_params = params


NET_FILE = os.path.join(_HERE, "net.bin")
net_loaded = False


def load_net(path=None, threshold=None):
    """Load a network exported by search/export_net.py. Returns True if loaded."""
    global net_loaded
    p = path or NET_FILE
    if not os.path.exists(p):
        return False
    t = threshold if threshold is not None else getattr(config, "NET_THRESHOLD", 64)
    net_loaded = bool(_lib.hc_load_net(p.encode(), int(t)))
    return net_loaded


def net_eval(cells, to_move):
    """(logits by board cell, value for to_move) from the C network, for tests."""
    logits, value = (ctypes.c_float * CELLS)(), ctypes.c_float()
    if not _lib.hc_net_eval(_Cells(*cells), to_move, logits, ctypes.byref(value)):
        return None
    return list(logits), value.value


def pattern_key(cells, cell, me):
    return _lib.hc_pattern_key(_Cells(*cells), cell, me)


def _flags(bridge=None, rave=None, extend=None, reuse=None, mohex=None, net=None):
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
    if pick(mohex, "USE_MOHEX_SEARCH", False):
        f |= F_MOHEX
    if pick(net, "USE_NET", True) and net_loaded:
        f |= F_NET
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
    _apply_mohex_params()
    move = _lib.hc_search(
        cells, to_move, float(budget_sec), int(threads), _flags(**flags), pri,
        getattr(config, "PRIOR_WEIGHT", 1.0), getattr(config, "UCT_C", 1.4),
        getattr(config, "RAVE_K", 500.0), getattr(config, "EXTEND_FRACTION", 0.5),
        visits, stats)
    last_stats.update(iterations=stats[0], nodes=stats[1], extended=bool(stats[2]), reused=stats[3],
                      win_rate=stats[4] / 1e6 if stats[4] >= 0 else None, best_visits=stats[5],
                      stopped_early=bool(_lib.hc_stopped_early()))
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


if AVAILABLE:
    if getattr(config, "USE_PATTERNS", True):
        load_patterns()
    load_net()
