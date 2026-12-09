"""Group 18 feature flags and shared constants."""

USE_STUDENT = False
# MCTS rollouts save cut bridges instead of filling the board
# purely at random. More accurate per rollout, ~10x fewer rollouts.
USE_BRIDGE_ROLLOUT = True
TEACHER_BUDGET_SEC = 10.0
MATCH_BUDGET_SEC = 1.0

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
