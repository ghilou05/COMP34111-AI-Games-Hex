# Search log (owner B, Laymoi)

What changed in `agents/Group018/search/`, why, and what it measured.
Newest first. Speed numbers come from `python3 -m agents.Group018.bench.speed`.

## How to build and run the compiled core

The search core is C (`search/csrc/hexcore.c`), loaded through `ctypes`
(`search/ccore.py`). If the library is missing, the agent prints one warning
and falls back to the Python MCTS (`search/mcts.py`). It still plays, just
about 50x slower.

```bash
# Mac, local testing only (makes libhexcore.local.so, git-ignored):
LOCAL=1 bash agents/Group018/build.sh

# Linux / for submission: build in the course build image, from the repo root
docker build --platform linux/amd64 --target build -t hex-build .
docker run --rm --platform linux/amd64 -v "$(pwd)":/home/hex -w /home/hex hex-build \
    bash agents/Group018/build.sh
```

`*.so` is git-ignored, so the built library is not committed. Build it in
`hex-build` just before making the submission `.tar`. The markers rebuild it
with the same `build.sh` (docs/GAME.md, "Compiled code and build.sh").

## Week 3: compiled core (#28-#36)

| Issue | Change | Flag in `config.py` |
|---|---|---|
| #29 | Rollouts in C: flat `int8` board, xorshift RNG, DFS win check | `USE_C_CORE` |
| #31 | Bridge-saving rollout in C. `save_bridge` becomes a precomputed table per (colour, cut cell), in the same order as `knowledge/bridges.py`, so it gives the same answers | `USE_BRIDGE_ROLLOUT` |
| #30 | Root parallelism (Chaslot et al. 2008): each thread grows its own tree, and root visit counts are summed. Threads only run inside our move, so nothing uses CPU while we are paused | `SEARCH_THREADS` (0 = up to 8) |
| #28 | Time manager: spreads what is left of the 300 s over our remaining moves, keeps 20 s in reserve, and is capped by `move_seconds` | `USE_TIME_MANAGER` |
| #32 | Extend-on-unstable (MoHex 2.0): if the most-visited move is not the best by win rate (among moves with at least 10% of the top visits), search 50% longer once | `USE_EXTEND_UNSTABLE`, `EXTEND_FRACTION` |
| #33 | RAVE / AMAF from the final rollout board, beta = sqrt(K / (3n + K)) | `USE_RAVE` (off), `RAVE_K` |
| #34 | Tree reuse: after our move and their reply, continue from that grandchild. A full reset happens after a swap, any other mismatch, or when the node pool is half full | `USE_TREE_REUSE` |
| #35 | Root priors hook: `best_move(state, t, priors)` adds `PRIOR_WEIGHT * p / (n + 1)` at the root, and the best prior is expanded first. `priors=None` behaves as before | `PRIOR_WEIGHT` |

Also:
- The rollout now answers a bridge cut made by the last tree move. The Python
  version starts the rollout with no last move, so it can't.
- The Python MCTS stays as the fallback and the reference implementation. It
  ignores priors.
- `experiments.py` adds `PythonCoreAgent`, `RaveAgent`, `NoReuseAgent` and
  `FastCAgent` for head-to-head benches.

### Correctness checks (`tests/test_search_core.py`)
- The C win check matches `grid.has_won` on 3,000 random boards.
- The C bridge reply matches `save_bridge` on 4,000 random positions, with
  more than 100 real saves among them.
- Plain C rollout win rate is within 4 points of `FastBoard.rollout`.
- Search finds the only winning cell, on 1 and 4 threads.
- Visits are legal and counted, tree reuse triggers after 2 moves but not after
  3, and RAVE plus priors run.
- The Python fallback and the time manager behave as expected.

### Speed (x86-64 Linux sandbox, 2 CPUs, 2 s per measurement; rerun in Docker on 8 CPUs)

| Measurement | Python | C core |
|---|---:|---:|
| Plain rollouts/s (empty board) | 31,997 | 819,006 |
| Bridge rollouts/s (empty board) | 2,803 | 228,817 |
| MCTS iterations/s, bridge rollouts, 1 thread (empty) | 2,582 | 146,104 |
| MCTS iterations/s, bridge rollouts, 1 thread (40 stones) | 3,102 | 157,622 |
| MCTS iterations/s, bridge rollouts, 2 threads (empty) | - | 252,527 |

Bridge-rollout MCTS is about **56x faster per thread** and scales with
threads. The marking machine has 8 CPUs.

### Strength (`bench/run_series.py`, 1 s per move cap)
- C core vs Python MCTS: **8-0** (4 as first player, 4 as second). Mean move time was 0.89 s for both, the slowest C move 1.5 s (one extension)
- C core vs NaiveAgent: **4-0**, no rule warnings
- C core at 0.25 s/move (`FastCAgent`) vs C core at 1 s/move: **3-5** (8
  games, too few to call; 95% range 4% to 71%). Mean move time was 0.23 s
  against 0.89 s

### Open questions for the team
- **Speed marks.** Speed is ranked on mean time per move, and it is 1/4 of
  performance. The C core gets in 0.25 s what Python got in about 10 s, so
  `MOVE_SECONDS` can probably drop a lot. Bench `FastCAgent` (0.25 s) against
  `MyAgent` (1 s) before choosing.
- **RAVE** is off until a bench shows it helps.
- **Teacher data** (`bench/selfplay.py`) now uses the C core automatically, so
  10 s per move searches far deeper than before. Use `SEARCH_THREADS = 1` with
  8 workers.

## Week 2

- **Teacher mode (#16, PR #27):** `search()` returns `(move, root visit
  counts)`. `teacher_move` exposes the visit counts for CNN training.
  `bench/selfplay.py` writes JSONL training data. 40 games at 3 s gave 1,122
  positions in 7.7 min on 8 workers.
- **Final move = most-visited child**, not the best win rate. Visit counts are
  steadier: a move with a few lucky wins can have a high win rate.
- **Budgets:** `TEACHER_BUDGET_SEC = 10.0`, `MATCH_BUDGET_SEC = 1.0`.
- **Speed (#18):**

  | Measurement | Mac native | Docker (amd64, emulated) |
  |---|---:|---:|
  | Old engine board, rollouts/s | 46 | 19 |
  | FastBoard rollouts/s | 65,995 | 33,232 |
  | MCTS iterations/s (empty) | 27,578 | 15,421 |
  | MCTS iterations/s (40 stones) | 34,392 | 19,102 |

## Week 1

- **FastBoard (#6):** a flat list of 121 ints with a precomputed neighbour
  table. It replaced engine-board deep copies, about 1,400x faster rollouts.
- **UCT MCTS:** select, expand, simulate, backpropagate, with C = 1.4 and a
  fixed time per move.
