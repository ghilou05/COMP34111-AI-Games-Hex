# MoHex headless batch self-play on CSF3 — feasibility (research only)

**Doc pack:** [HEX-CSF3-README.md](../HEX-CSF3-README.md) · **Why consider it:** [HEX-CSF3-DATA-SCALING.md](./HEX-CSF3-DATA-SCALING.md) (top-1 still climbing at 100% of current data)

**Not started:** no generation job run. **Scope:** `~/scratch/hex` only; do not touch mirage paths.

## 1. Is headless batch MoHex feasible?

**Yes.** The upstream MoHex program is the **Benzene** engine CLI in **GTP mode**: stdin/stdout protocol, no GUI, no human moves. Group 18’s wrapper already drives it as a **non-interactive subprocess**.

| Mechanism | Detail |
|-----------|--------|
| **Interface** | `subprocess.Popen([mohex_path], stdin=..., stdout=...)` — see `agents/Group018/bench/mohex_selfplay.py` class `GTP` |
| **Moves** | `reg_genmove b\|w` (search), `mohex-values` (root visits), `play`, `clear_board`, `quit` |
| **Output** | Append **JSONL** lines: `cells`, `to_move`, `visits`, `move`, `result`, `source: "mohex"` |
| **Parallelism** | `multiprocessing.Pool(--workers)` — one MoHex **process per worker** |
| **Memory cap** | `param_mohex max_memory 300000000` (~300 MB per process) so **~8 workers ≈ 2.4 GB** |

MoHex is **not** vendored in this repo; you need a **built `mohex` binary** on CSF (see blockers).

**Literature:** Gao et al. collected ~1M positions from MoHex 2.0 self-play on cloud CPUs ([IEEE TG 2017](https://doi.org/10.1109/tg.2017.2785042)); same family of tool as `mohex_selfplay.py`.

---

## 2. Existing repo script

**Use:** `agents/Group018/bench/mohex_selfplay.py` (Layomi; MoHex teacher JSONL).

**Concrete command** (from repo root, after `mohex` exists):

```bash
cd ~/scratch/hex
source ~/hexenv/bin/activate   # Python only; mohex is a native binary
python3 -m agents.Group018.bench.mohex_selfplay \
  --mohex ~/scratch/hex/bin/mohex \
  --games 23000 \
  --workers 8 \
  --time 1.0 \
  --random-opening 2 \
  --seed 42 \
  --out ~/scratch/hex/teacher_data/mohex_gen.jsonl
```

**Alternatives (not MoHex teacher):** `bench/selfplay.py` — Group 18 **MCTS** teacher (`reg_genmove` not used); same JSONL shape, different visit quality.

There is **no** checked-in `mohex` binary, `build-mohex.sh`, or CSF sbatch for generation yet.

---

## 3. Target ~1M positions — sizing

**Anchor from current data** (`mohex.jsonl` + `mohex2.jsonl` on CSF): **132,238 positions / 3,001 games ≈ 44 positions/game** (11×11, after random-opening plies, game can end early).

| Target | Approx. games (`÷ 44`) |
|--------|-------------------------|
| 1,000,000 positions | **~22,700 games** |

**Rough wall-clock (order of magnitude):**

- Per game: ~40–55 searched plies × `--time 1.0` s/move + GTP overhead → **~50–70 s wall per game per worker** (very rough).
- With **`--workers 8`** on one 8-core node:  
  `22,700 / 8 × 60 s` → **~47 h** (40–55 h band if `--time 1.0`).
- Halving `--time 0.5` → **~24–28 h** (weaker teacher per move).
- **Single `multicore_sm` job** at 48 h wall is plausible; or **job array** (e.g. 4× ~5,700 games) on 4 nodes → **~12 h** wall clock if slots available.

**Scaling law note:** Your data-scaling run showed **+~10 pp top-1 per 10× train data** down to 132k; **~1M positions is justified** if generation cost is acceptable.

---

## 4. Example `multicore_sm` sbatch (sketch)

Run on a **compute node**, not login. Adjust partition name if `multicore_sm` differs.

```bash
#!/bin/bash --login
#SBATCH -p multicore_sm
#SBATCH -n 8
#SBATCH --mem=16G
#SBATCH -t 2-00:00:00
#SBATCH -J mohex-jsonl
#SBATCH -o ~/scratch/hex/logs/mohex-gen-%j.out

cd ~/scratch/hex
source ~/hexenv/bin/activate
export OMP_NUM_THREADS=1

MOHEX=~/scratch/hex/bin/mohex
OUT=~/scratch/hex/teacher_data/mohex_1m.jsonl
GAMES=22700

python3 -m agents.Group018.bench.mohex_selfplay \
  --mohex "$MOHEX" \
  --games "$GAMES" \
  --workers 8 \
  --time 1.0 \
  --out "$OUT" \
  --seed 42
```

**Optional job array** (four shards, ~5,700 games each, merge JSONL after):

```bash
#SBATCH -a 0-3
GAMES=5675
SEED=$((42 + SLURM_ARRAY_TASK_ID))
OUT=~/scratch/hex/teacher_data/mohex_1m_part${SLURM_ARRAY_TASK_ID}.jsonl
# --games $GAMES --seed $SEED --out $OUT
```

**CSF constraints**

| Topic | Guidance |
|-------|----------|
| **Where** | Clone/repo, `bin/mohex`, `teacher_data/`, logs under **`~/scratch/hex/`** only |
| **Partitions** | **CPU `multicore_sm`** (or `multicore`) — **not** GPU; generation is CPU/GTP |
| **Login nodes** | **Do not** run long self-play on login ([CSF tutorial](docs/CSF/10-min_tutorial.md)) |
| **Modules** | Generation needs **gcc/cmake** for one-time Benzene build, not `libs/cuda` |
| **Python** | `~/hexenv` (already used for training) |
| **Memory** | Request **≥8–16 GB** for 8×300 MB MoHex processes + Python |
| **Mirage** | No paths under `~/comp30030-mirage-ablation` or its scratch |

---

## 5. Blockers and prerequisites

| Priority | Blocker | Mitigation |
|----------|---------|------------|
| **P0** | **No `mohex` on CSF today** | Build once from [benzene-vanilla-cmake](https://github.com/cgao3/benzene-vanilla-cmake) (research docs) into `~/scratch/hex/bin/mohex`; test `echo 'boardsize 11' \| ./mohex'` or smoke 1-game self-play |
| **P1** | **Build recipe not in COMP34111 repo** | Document steps in `~/scratch/hex/docs/` or a small `scripts/csf3/build-mohex.sh`; course **Dockerfile** does not include Benzene |
| **P2** | **Benzene LGPL** | Build/use for **offline teacher data**; do not redist unclearly — align with course/group policy |
| **P3** | **Long walltime / queue** | 1M @ 8 workers may need **48 h** or job array; check `sacct` / `seff` on a **100-game pilot** first |
| **P4** | **Teacher quality vs speed** | `--time 1.0` matches existing `mohex_all`; lower time scales wall time but may hurt labels |

**Pilot before 22k games:** `--games 100 --workers 8`, measure positions/min from log lines in `mohex_selfplay.py` (`game n/N: ... min`), extrapolate.

---

## 6. Verdict

| Question | Answer |
|----------|--------|
| Headless batch on CSF? | **Feasible** via GTP + `mohex_selfplay.py` |
| Command | `python3 -m agents.Group018.bench.mohex_selfplay --mohex … --games … --workers 8 --time 1.0 --out …` |
| ~1M positions wall time | **~2–2.5 days** (8 workers, 1 s/move) on one node; **~½ day** with 4-way job array if parallel nodes |
| Main blocker | **Obtain/build `mohex` binary on CSF**; then short pilot → full sbatch |

## References

- `agents/Group018/bench/mohex_selfplay.py`
- Gao et al. MoHex self-play dataset scale — [DOI 10.1109/tg.2017.2785042](https://doi.org/10.1109/tg.2017.2785042)
- Benzene / MoHex — [benzene.sourceforge.net](https://benzene.sourceforge.net/); CMake fork — [cgao3/benzene-vanilla-cmake](https://github.com/cgao3/benzene-vanilla-cmake)
- CSF: `docs/CSF/10-min_tutorial.md`, `docs/CSF/parallel_jobs.md`
- Data scaling: `docs/reports/HEX-CSF3-DATA-SCALING.md`