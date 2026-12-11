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

## Week 4: stopping early, safer fallback, clean-up (#43-#46)

- **Early stop (#43):** thread 0 checks the root every 1,024 iterations. If
  the most-visited move leads the second by more than the iterations left
  (from the rate so far), the search stops. It can't change the chosen move,
  it only saves time.
- **Decided games (#44):** the search also stops once the chosen move's win
  rate is at least 0.98 or at most 0.02. Neither stop happens before 10% of
  the budget or 2,000 visits on the best move. Flags: `USE_EARLY_STOP`,
  `USE_FAST_DECIDED`, `FAST_WIN_RATE`, `FAST_LOSS_RATE`.
- **Fallback (#45):** after an error, `MyAgent` plays the move from a 0.2 s
  Python search instead of a random move.
- **Clean-up (#46):** removed the unused `MATCH_BUDGET_SEC` and `USE_STUDENT`;
  `teacher_data/` and `runs/` are git-ignored.

| 10 games, 1 s cap, 2 CPUs, `--workers 1` | Wins | Mean time per move |
|---|---:|---:|
| MyAgent (stopping on) | 5 | 0.67 s |
| `NoEarlyStopAgent` (stopping off) | 5 | 1.09 s |

38% less time per move with no visible loss in strength. The time without
stopping is above 1 s because extend-on-unstable adds up to 50%.

8 CPUs in Docker, 20 games: stopping on won 9, off won 11 (95% range for
the win rate 23-67%), mean time per move 0.76 s against 1.13 s. Over both
runs that is 14-16 in 30 games: no measurable strength loss. Early stop
can't change the chosen move, but the decided-game stop trusts rollout win
rates, which can be overconfident, so its thresholds were then raised from
0.95 / 0.05 to 0.98 / 0.02 to only cut genuinely decided positions.

To repeat on 8 CPUs in Docker:

```bash
python3 -m agents.Group018.bench.run_series \
    --a "agents.Group018.MyAgent MyAgent" \
    --b "agents.Group018.experiments NoEarlyStopAgent" \
    --games 20 --workers 1 --out bench_results/early_stop.csv
```

## Week 3c: 8-CPU results, faster moves, opening book, swap map

### Results on 8 CPUs (Docker, `bench/mohex_tests.sh`)

| Search | MCTS iterations/s |
|---|---:|
| Python MCTS, bridge rollouts | 3,509 |
| C core, 1 thread | 132,650 |
| C core, 8 threads | 917,706 |

About 260x the old search per second; 8 threads give 6.9x one thread.

- MoHex-style search vs W3 search, 20 games: **18-2** (90%). With the
  sandbox games: **35-5** overall, roughly +340 Elo.
- MoHex-style at **0.25 s/move** vs W3 at **1 s/move** (10 games, 2 CPUs):
  **6-4**. Same strength or better at a quarter of the time, which matters
  for the speed mark (mean time per move). Mean 0.26 s vs 0.92 s per move.

### Where the time goes (one move, 40 stones)
Outside the search, everything (BoardState copy 0.55 ms, win/block check
0.76 ms, FastBoard conversion 0.02 ms) is about 1.5 ms. The rest of each
move is the thinking budget, so the speed lever is `MOVE_SECONDS`, not
rewriting more code in C/C++.

In MoHex mode one iteration costs about 14 us on one thread: ~55% tree
walk (selection over ~100 children per level plus the RAVE update), ~35%
rollout, ~10% win check (gprof).

### Pattern priors, retrained
11,805 positions (two self-play runs, 194 games). On held-out positions the
weights pick the teacher's move 11% of the time (top-1) against ~1% for a
uniform guess, and raise the log-likelihood from -4.50 to -4.15 per move.
Small 6-cell patterns are a weak predictor (MoHex used 12/18-cell ones),
so their game value still needs the 8-CPU test.

### Opening book
`search/book.py` + `bench/make_book.py`: one long search per early
position (Red's turn 3 after our opening, Blue's turn 2 when not swapping),
saved in `search/book.json`. Book moves are instant. The file is not built
yet: run `python3 -m agents.Group018.bench.make_book --budget 20` in Docker
(~1 hour). No file = no book.

### Swap map, off by default
`bench/make_swapmap.py` searches every Red first move and records Red's win
rate (`knowledge/swap_map.json`, 2 s per move so far). The strongest cells
lie on the short diagonal, which matches what the Hex literature conjectures
about winning first moves (Hayward's talks). But the values are compressed
around 50% (random rollouts), so the 50% threshold is not calibrated: the
map would swap only 6 of 121 openings, where expert practice swaps nearly
every central opening (closer to Ghiles's distance rule). So
`USE_SWAP_MAP = False` until it beats the rule in games.

## Week 3f: network inside the C search

The C core can now run a policy/value network (`search/netref.py` HexNet, an
AlphaZero-style ResNet) during the MoHex-style search, the MoHex-CNN way:
when a node reaches `NET_THRESHOLD` visits (and always at the root), its
children's priors are replaced by the network's policy (softmax over the
legal moves). Training stays in PyTorch; `search/export_net.py` folds
BatchNorm into the convolutions and writes `search/net.bin`, which
`search/ccore.py` loads at start-up. No file = no network (patterns only).

- Input, canonical for the side to move: Blue positions are transposed with
  colours swapped. Planes: mine, theirs, all-ones. Output: 121 policy
  logits + tanh value. Same encoding in `netref.encode` and the C code.
- Test: the C forward pass matches PyTorch to 1e-3 on random positions for
  both colours, with non-trivial BatchNorm statistics.
- Cost on one core: 4 blocks x 32 filters 0.66 ms per evaluation; 6x64
  3.7 ms; 10x128 25 ms. With `NET_THRESHOLD = 256` a 4x32 network costs
  about 27% of the iterations (79k -> 58k per second per thread).
  Bigger networks need a higher threshold.
- Value head (`NET_VALUE_WEIGHT`, default 0 = off): when a node is
  evaluated by the network, its value is stored as P(Red wins). Each
  backed-up result becomes (1 - w) * rollout + w * value of the deepest
  evaluated node on the path, so the network's judgement of a position is
  mixed with the random playout (MoHex-3HNN added a value head to MoHex-CNN
  and got stronger). RAVE statistics stay rollout-only. `NetValueAgent`
  tests w = 0.5 against the default.

## Week 3e: self-play data fix

Bug found: `bench/selfplay.py` imported the Python `mcts.search` directly, so
all self-play data so far (the 11,805 positions behind `patterns.txt`, and the
week-2 teacher data) came from the slow Python search (~1,100 root visits per
move at 0.4 s), not the C core. Fixed: it now uses `search.search`, which
picks the C core when built (~20,000 root visits per move at 0.2 s on one
thread). Regenerate training data and patterns with the fixed script.

## Week 3d: last year's top agent

The marked games are against 20 of last year's bots (40 games). Last year's
top agent (public repo, AlphaZero-style: 10-block ResNet policy + value net
trained by self-play on CSF3 GPUs, PUCT search in Python, phase-based time)
was used as a test opponent only; none of its code or weights are in our bot.

| Our setting | vs last year's top (2 CPUs, 4 games each) |
|---|---|
| 1 s/move | 0-4 |
| 3 s/move | 2-2 |
| Full clock, phase-weighted (`PhaseTimeAgent`, 4.6 s/move mean) | 0-4 |

Total 2-10: it is stronger, and extra thinking time alone does not close the
gap. A trained network is the difference (as MoHex-CNN vs MoHex 2.0 showed),
so the next step is our own policy/value CNN as priors in the C search.

The phase-weighted time manager (`USE_PHASE_TIME`, off by default) spends
little in the opening, most in moves 10-40, little in the endgame.

## Week 3b: MoHex-style search and pattern priors (#38)

Sources: Huang, Arneson, Hayward, Müller, Pawlewicz, "MoHex 2.0: a
pattern-based MCTS Hex player" (CG 2013), and the default search parameters
in Benzene's `MoHexSearch.cpp` (the MoHex code base, LGPL-3). Only ideas and
parameter values are used; all code and pattern weights here are our own.

What MoHex does differently, and what we copied (`USE_MOHEX_SEARCH`):

| MoHex 2.0 | Ours now | Config |
|---|---|---|
| No UCB exploration term (bias constant 0); exploration comes from RAVE and priors | `UCT_C` is not used in MoHex mode | |
| RAVE with Fuego weighting: w = r / (n (1/2.12 + r/830) + r) | same | `MOHEX_RAVE_INIT`, `MOHEX_RAVE_FINAL` |
| First-play urgency 0.35 for children with no data | same | `MOHEX_FPU` |
| All children created at once after 10 visits; each starts at RAVE 0.5 over 8 games | same | `MOHEX_EXPAND` |
| Progressive bias 2.47 * prior / sqrt(n + 1), prior from pattern weights | same, with our own weights | `MOHEX_PB` |
| Pattern weights trained by Coulom's MM from ~35k games, 6/12/18-cell patterns | MM on our own C-core self-play, 6-cell patterns, local/global split | `bench/train_patterns.py` |
| Pattern-weighted rollouts | not done: the paper reports only a slight gain at over 2x slower rollouts | |
| Inferior cells, virtual connections, endgame solver | not done (future work) | |

Pattern key (`bench/patterns.py`, `pattern_key` in `hexcore.c`): the 6
neighbours of an empty cell, each empty / mine / theirs / my edge / their
edge, seen by the player to move. Blue reads the board transposed, so one
table serves both colours, and a pattern shares its key with its 180-degree
rotation (both checked by tests). Local = touches the opponent's last move.

Training: `bench/selfplay.py` (0.4 s per move, 1 thread per worker; see the
correction in week 3e: this data came from the Python search) gave 4,396 positions from 72 games in 15 min on 2 CPUs.
MM with a prior of 1 virtual win per pattern gives 1,017 weights in
`search/patterns.txt`, loaded by `search/ccore.py` at start-up. More games
will give better weights; rerun:

```bash
python3 -m agents.Group018.bench.selfplay --games 400 --workers 8 --budget 0.4 --out teacher_data/sp.jsonl
python3 -m agents.Group018.bench.train_patterns teacher_data/sp.jsonl
```

(set `SEARCH_THREADS = 1` while generating so 8 workers don't fight over CPUs.)

Results (1 s/move cap, 2-CPU sandbox):
- MoHex-style search (uniform priors) vs W3 search: **10-0**
- MoHex-style search + our patterns vs uniform priors: **8-4** on 2 CPUs,
  but **6-14** on 8 CPUs (20 games, Docker). Those weights came from the
  Python-search data (see week 3e), so patterns are **off by default**
  (`USE_PATTERNS = False`) until retrained on C-core data and retested.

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
