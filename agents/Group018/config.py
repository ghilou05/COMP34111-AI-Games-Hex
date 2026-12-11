"""Group 18 feature flags and shared constants."""

# MCTS rollouts save cut bridges instead of filling the board
# purely at random. More accurate per rollout, ~10x fewer rollouts.
USE_BRIDGE_ROLLOUT = True
TEACHER_BUDGET_SEC = 10.0

# ---- Search (owner B, issues #28-#35; see docs/SEARCH-LOG.md) ----
USE_C_CORE = True           # compiled core if libhexcore.so loads, else Python MCTS
SEARCH_THREADS = 0          # 0 = min(8, CPUs); root parallelism (#30)
USE_TIME_MANAGER = True     # spread the 300 s clock (#28); move_seconds is the cap
USE_EXTEND_UNSTABLE = True  # search longer when visits and win rate disagree (#32)
EXTEND_FRACTION = 0.5
USE_RAVE = False            # RAVE/AMAF (#33), off until the bench says it helps
RAVE_K = 500.0
USE_TREE_REUSE = True       # keep the subtree between our moves (#34)
PRIOR_WEIGHT = 1.0          # root progressive bias weight (#35)
UCT_C = 1.4

# ---- MoHex-style search (#38; Huang et al. 2013, Benzene defaults) ----
USE_MOHEX_SEARCH = True     # batch expansion + Fuego RAVE (18-2 vs the old search on 8 CPUs)
MOHEX_RAVE_INIT = 2.12
MOHEX_RAVE_FINAL = 830.0
MOHEX_FPU = 0.35            # first-play urgency
MOHEX_PB = 2.47             # progressive bias constant
MOHEX_EXPAND = 10           # visits before a node's children are created
USE_BOOK = True             # opening book, search/book.json; missing file = no book
USE_SWAP_MAP = False        # swap/opening from knowledge/swap_map.json ; off until validated
USE_PHASE_TIME = False      # phase-weighted time manager, see search/timeman.py
USE_NET = True              # network priors if search/net.bin exists (MoHex-style search only)
NET_THRESHOLD = 256         # node visits before its children's priors come from the network
NET_VALUE_WEIGHT = 0.0      # 0..1: blend the network's value into backed-up results (0 = rollouts only)
USE_PATTERNS = False        # pattern priors from search/patterns.txt; off: lost 6-14 vs no patterns (8 CPUs)

# ---- Stopping before the move's time is up (speed mark) ----
USE_EARLY_STOP = True       # stop once the best move can't be caught in the time left (#43)
USE_FAST_DECIDED = True     # stop once the game looks decided (#44)
FAST_WIN_RATE = 0.95        # chosen move's win rate at or above this: play it
FAST_LOSS_RATE = 0.05       # at or below this: more thinking won't save the game
STOP_MIN_FRACTION = 0.1     # never stop before this fraction of the move's budget
STOP_MIN_VISITS = 2000      # nor before the best move has this many visits
