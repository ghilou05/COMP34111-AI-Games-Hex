"""EXPERIMENT-ONLY agents for benchmarking. Never submitted (cmd.txt points at MyAgent).

Each one is MyAgent with a single setting changed, so the bench can play
them head-to-head against the real MyAgent:

    "agents.Group018.experiments PlainRolloutAgent"   # bridge rollouts OFF
    "agents.Group018.experiments BridgeRolloutAgent"  # bridge rollouts ON
    "agents.Group018.experiments PureMCTSAgent"       # no knowledge code at all
    "agents.Group018.experiments QuickAgent"          # 0.5 s per move
    "agents.Group018.experiments LongThinkAgent"      # 3 s per move
    "agents.Group018.experiments PythonCoreAgent"     # Python MCTS, no C core
    "agents.Group018.experiments RaveAgent"           # RAVE on
    "agents.Group018.experiments NoReuseAgent"        # no tree reuse / extend
    "agents.Group018.experiments FastCAgent"          # C core, 0.25 s per move

How the switch works: search/mcts.py reads config.USE_BRIDGE_ROLLOUT every
rollout, and each agent runs in its own process with its own copy of
config, so setting the flag here only affects this agent.
Caveat: with Hex.py --debug, or on Windows, both agents share ONE process,
so the flag would affect both. Run these experiments normally (or in Docker).
"""

from __future__ import annotations

import random

from agents.Group018 import config
from agents.Group018.MyAgent import MyAgent
from agents.Group018.core import BoardState
from agents.Group018.search import best_move
from src.Board import Board
from src.Colour import Colour
from src.Move import Move


class PlainRolloutAgent(MyAgent):
    """MyAgent with Laymoi's original plain random rollouts."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.USE_BRIDGE_ROLLOUT = False


class BridgeRolloutAgent(MyAgent):
    """MyAgent with bridge-saving rollouts, whatever config.py says."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.USE_BRIDGE_ROLLOUT = True


class PureMCTSAgent(MyAgent):
    """MCTS only: no opening book, no swap rule, no win/block check, and plain
    rollouts. Measures how much the knowledge code adds."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.USE_BRIDGE_ROLLOUT = False

    def make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        try:
            state = BoardState.from_board(board, to_play=self.colour)
            x, y = best_move(state, self.move_seconds)
            return Move(x, y)
        except Exception:
            empties = [Move(t.x, t.y) for row in board.tiles for t in row if t.colour is None]
            return random.choice(empties)


class QuickAgent(MyAgent):
    """MyAgent thinking 0.5 s per move instead of 1 s."""

    move_seconds = 0.5


class LongThinkAgent(MyAgent):
    """MyAgent thinking 3 s per move (~180 s of the 300 s clock at most)."""

    move_seconds = 3.0

class PythonCoreAgent(MyAgent):
    """MyAgent forced onto the pure-Python MCTS (no compiled core)."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.USE_C_CORE = False


class RaveAgent(MyAgent):
    """MyAgent with RAVE/AMAF on (#33)."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.USE_RAVE = True


class NoReuseAgent(MyAgent):
    """MyAgent without tree reuse (#34) or extend-on-unstable (#32)."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.USE_TREE_REUSE = False
        config.USE_EXTEND_UNSTABLE = False


class FastCAgent(MyAgent):
    """MyAgent on the compiled core thinking 0.25 s per move (speed marks)."""

    move_seconds = 0.25


class MoHexSearchAgent(MyAgent):
    """MyAgent with the MoHex-style search (#38): batch expansion, Fuego RAVE,
    first-play urgency and pattern priors (search/patterns.txt if present)."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.USE_MOHEX_SEARCH = True


class NoPatternsAgent(MyAgent):
    """MyAgent with MoHex-style search but uniform priors (patterns.txt ignored)."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        from agents.Group018.search import ccore
        if ccore.AVAILABLE:
            ccore.load_patterns(path="/nonexistent")


class W3SearchAgent(MyAgent):
    """MyAgent with the week-3 C search (MoHex-style search off)."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.USE_MOHEX_SEARCH = False


class PhaseTimeAgent(MyAgent):
    """MyAgent using the whole clock: phase-weighted budget, up to 7 s a move."""

    move_seconds = 7.0

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.USE_PHASE_TIME = True


class NetValueAgent(MyAgent):
    """MyAgent with the network's value head blended 50/50 with rollouts
    (needs search/net.bin)."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.NET_VALUE_WEIGHT = 0.5


class NoEarlyStopAgent(MyAgent):
    """MyAgent that always thinks for its full budget (early stop and fast
    decided-game moves off), to measure what stopping early saves."""

    def __init__(self, colour: Colour):
        super().__init__(colour)
        config.USE_EARLY_STOP = False
        config.USE_FAST_DECIDED = False
