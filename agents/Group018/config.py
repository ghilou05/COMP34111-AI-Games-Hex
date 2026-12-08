"""Group 18 feature flags and shared constants."""

USE_STUDENT = False
# MCTS rollouts save cut bridges instead of filling the board
# purely at random. More accurate per rollout, ~10x fewer rollouts.
USE_BRIDGE_ROLLOUT = True
TEACHER_BUDGET_SEC = 10.0
MATCH_BUDGET_SEC = 1.0
