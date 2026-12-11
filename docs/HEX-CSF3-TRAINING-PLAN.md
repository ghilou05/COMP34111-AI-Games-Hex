# Hex CNN training on CSF3 — dual-track plan (Group 018)

**Status:** **executed on CSF** (dual train job `26278575`; scaling job `26284706`) — see [HEX-CSF3-README.md](./HEX-CSF3-README.md)  
**Branch:** `feat/csf3-hex-training`  
**Last updated:** 2026-12-10

## Goal

Train **two student CNNs** on the same MoHex teacher data so the team can choose at a meeting:

| Track | Code | Default integration after training |
|-------|------|-----------------------------------|
| **A — Idris** | `agents/Group018/ml/` | `best.pt` → needs **PyTorch inference** hook (`ml/inference.py`, `ml/student.py`, search/MyAgent) |
| **B — Layomi (search)** | `agents/Group018/search/netref.py` | `model.pt` + **`net.bin`** → drop-in for **C MoHex search** (`USE_NET`, `search/net.bin`) |

Both distil the teacher’s root **visit distribution** (policy) and **game result** (value) from JSONL self-play. They differ in **input encoding**, **training script**, and **runtime wiring** — not only in “one export step at the end.”

## Training data (single source of truth)

- **Use:** `data/mohex_all.zip` only.
  - `mohex.jsonl` (~30 MB)
  - `mohex2.jsonl` (~87 MB)
- **Do not use for this run:** `data/sp_c.zip`, `data/selfplay_11805.zip` (redundant / poor targets per earlier notes).

**On CSF** (after unzip):

```text
~/scratch/hex/teacher_data/mohex.jsonl
~/scratch/hex/teacher_data/mohex2.jsonl
```

Optional combined file for Track A only:

```bash
cat teacher_data/mohex.jsonl teacher_data/mohex2.jsonl > teacher_data/mohex_all.jsonl
```

Schema matches `bench/selfplay.py` / `bench/mohex_selfplay.py` (cells, to_move, visits, result, game, …).

## CSF isolation (do not touch mirage)

| Hex (this plan) | Other project — **off limits** |
|-----------------|--------------------------------|
| `~/scratch/hex/` | `~/comp30030-mirage-ablation/`, `~/scratch/comp30030-mirage-ablation/` |
| `~/hexenv` (venv + `pip torch`) | mirage conda / Slurm scripts / running jobs |

Agent SSH: multiplexed `ssh csf3` (`ssh -O check csf3` → `Master running`). Do not cancel or modify unrelated Slurm jobs.

## One-time CSF setup

```bash
mkdir -p ~/scratch/hex/teacher_data
cd ~/scratch
git clone https://github.com/ghilou05/COMP34111-AI-Games-Hex.git hex   # or push/pull feat/csf3-hex-training
cd hex
module purge
module load libs/cuda/12.8.1
python3 -m venv ~/hexenv
source ~/hexenv/bin/activate
pip install --upgrade pip
pip install torch numpy
```

Upload data from Mac (example):

```bash
scp data/mohex_all.zip csf3:~/scratch/hex/teacher_data/
ssh csf3 'cd ~/scratch/hex/teacher_data && unzip -o mohex_all.zip'
```

## Smoke tests (login node, ~2–5 minutes each, no GPU)

From `~/scratch/hex` with `~/hexenv` active:

**Track A (Idris):**

```bash
head -2000 teacher_data/mohex.jsonl > /tmp/small.jsonl
python3 -m agents.Group018.ml.train --data /tmp/small.jsonl --epochs 1 \
  --output runs/smoke-idris/best.pt
```

**Track B (Layomi / netref):**

```bash
head -2000 teacher_data/mohex.jsonl > /tmp/small.jsonl
python3 -m agents.Group018.search.train_net /tmp/small.jsonl --epochs 1 --out runs/smoke-naomi
# expect runs/smoke-naomi/model.pt and net.bin
```

## GPU job design

- **Partition:** `gpuL` (L40S) or `gpuA` (A100); **not** CPU `multicore` (mirage-style).
- **Resources:** `#SBATCH -G 1`, `-n 8`, walltime ~6–12 h depending on sweep depth.
- **Order:** smoke on login node → submit batch → monitor `squeue` / `tail -f slurm-*.out`.

Suggested **single Slurm script** runs tracks sequentially on one GPU (avoids queue twice):

```bash
cd ~/scratch/hex
sbatch scripts/csf3/train-dual.sbatch
```

Equivalent manual commands are below if you prefer not to use the script.

### Track A — Idris (`ml/train.py`)

| Setting | Value |
|---------|--------|
| Data | `teacher_data/mohex_all.jsonl` (concat) **or** extend train to accept two paths |
| Architecture | **6 blocks × 64 channels** (fixed in `train.py` today) |
| Epochs | **50** (early stopping `patience=7`) |
| Batch | **128** (reduce if OOM) |
| Output | `runs/idris-6x64/best.pt` |

**Optional size ablation (same encoding, for meeting comparison):** requires exposing `--channels` / `--num-blocks` in `ml/train.py` (not in CLI yet). If added before CSF:

- `runs/idris-4x32/best.pt`
- `runs/idris-6x32/best.pt`
- `runs/idris-6x64/best.pt` (default)

**Metrics:** `runs/idris-*/log.csv` — same columns as Track B (`epoch`, `train_policy`, `train_value`, `val_policy`, `val_value`, `val_top1`, `seconds`). Track A policy loss masks illegal moves in softmax; interpret absolute `val_policy` vs Layomi with that in mind — `val_top1` and `val_value` are the main comparators.

### Track B — Layomi / search (`search/train_net.py`)

Uses **canonical encoding** (`netref.encode`) and exports **`net.bin`** for C.

**Full data** — pass both JSONL files (supported via `nargs="+"")`:

```bash
DATA="teacher_data/mohex.jsonl teacher_data/mohex2.jsonl"
```

**Architecture sweep** (same recipe as legacy `TRAINING-CSF3.md`, but on `mohex_all` only):

| Run | Flags | Output dir | Notes |
|-----|-------|------------|--------|
| 1 | `--blocks 4 --filters 32 --epochs 20` | `runs/naomi-b4f32` | Fastest inference (~0.7 ms/eval, search log) |
| 2 | `--blocks 6 --filters 32 --epochs 20` | `runs/naomi-b6f32` | Deeper |
| 3 | `--blocks 6 --filters 48 --epochs 20` | `runs/naomi-b6f48` | Stronger, slower |

Common flags: `--batch 512` (use `--batch 256` if OOM).

**Metrics:** `log.csv` columns `val_policy`, `val_value`, `val_top1` (see `docs/TRAINING-CSF3.md` §6).

## Deliverables to bring back from CSF

Zip and share with the team (e.g. Leeko + Idris + Layomi):

**Track A**

- `runs/idris-*/best.pt` (includes `model_config` in checkpoint)
- `runs/idris-*/log.csv`

**Track B (per size)**

- `runs/naomi-*/net.bin` ← bot-ready path for C search
- `runs/naomi-*/model.pt`
- `runs/naomi-*/log.csv`

```bash
scp -r csf3:~/scratch/hex/runs ./csf3-runs-YYYYMMDD
```

## Choosing at the meeting (what to compare)

| Question | Track A (Idris) | Track B (Layomi) |
|----------|-----------------|-----------------|
| Val policy / top-1 move match teacher? | `log.csv` → `val_top1`, `val_policy` | same columns in `log.csv` |
| Val value sensible? | `log.csv` → `val_value` | `val_value` &lt; ~0.8 |
| Inference cost on 8 CPUs? | 6×64 ≈ heavier unless smaller ablation run | compare `b4f32` vs `b6f48` using SEARCH-LOG timings |
| Integration effort before tournament? | **High** — implement load + `encode_board` + priors into search | **Low** — copy chosen `net.bin` to `agents/Group018/search/` |
| Encoding | colour plane, no Blue transpose | canonical transpose + all-ones plane |

**Decision rule (suggested):**

1. If **`net.bin` + C** path meets accuracy **and** speed → ship Layomi checkpoint for production.
2. If Idris metrics are clearly better → budget integration work on `ml/inference` + search hook; keep Layomi run as fallback.
3. Do **not** copy Idris `best.pt` into `search/net.bin` without a new export — formats and graphs differ.

## Post-training integration (out of scope for CSF job, in scope for repo)

- **Layomi:** `cp runs/naomi-b*/net.bin agents/Group018/search/net.bin`; tune `NET_THRESHOLD`, `NET_VALUE_WEIGHT` in `config.py`; `experiments.py` / bench games.
- **Idris:** implement `ml/inference.py`, wire `student.policy_prior` or pass priors into search root; keep `USE_STUDENT` / config flags documented.

## Execution checklist (agent-friendly)

- [x] `ssh -O check csf3` → master running
- [x] Confirm no commands touch `~/comp30030-mirage-ablation` or `~/scratch/comp30030-mirage-ablation`
- [x] `~/scratch/hex` clone up to date; `~/hexenv` + CUDA module
- [x] `mohex.jsonl` + `mohex2.jsonl` on CSF
- [x] Login-node smokes (both tracks)
- [x] Submit GPU job (dual track + Layomi sweep) — `scripts/csf3/train-dual.sbatch`
- [ ] `scp` `runs/` home (optional; metrics in [reports/HEX-CSF3-CNN-RESULTS.md](./reports/HEX-CSF3-CNN-RESULTS.md))
- [x] Data-scaling subset runs — `scripts/csf3/train-scaling.sbatch` → [reports/HEX-CSF3-DATA-SCALING.md](./reports/HEX-CSF3-DATA-SCALING.md)

## References

- Teacher JSONL format: `agents/Group018/bench/selfplay.py`
- Track A: `agents/Group018/ml/model.py`, `train.py`, `dataset.py`, `encoding.py`
- Track B: `agents/Group018/search/netref.py`, `train_net.py`, `export_net.py`
- C runtime: `agents/Group018/search/csrc/hexcore.c`, `config.USE_NET`
- SSH: [CSF3 connecting](https://ri.itservices.manchester.ac.uk/csf3/getting-started/connecting/) (multiplex `ControlMaster` on Mac recommended)
- Superseded data note: `docs/TRAINING-CSF3.md` (old `sp_c` + `mohex` pair — use this plan instead)