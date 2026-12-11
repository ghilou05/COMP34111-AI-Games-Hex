# CSF3 Hex CNN training — results and analysis (Group 018)

**Doc pack:** [HEX-CSF3-README.md](../HEX-CSF3-README.md) · **Next:** [HEX-CSF3-DATA-SCALING.md](./HEX-CSF3-DATA-SCALING.md) (more data still helps) · [MOHEX-BATCH-CSF3-FEASIBILITY.md](./MOHEX-BATCH-CSF3-FEASIBILITY.md)

**Date:** 2026-12-10  
**Job:** Slurm `26278575` (`hex-dual-cnn`, partition `gpuL`)  
**Wall time:** 6 min 54 s (one job: Idris + three Layomi sizes, sequential on one GPU)  
**Data:** `mohex.jsonl` + `mohex2.jsonl` from `data/mohex_all.zip` (~132,238 positions, 3,001 games)  
**Artifacts:** CSF `~/scratch/hex/runs/` · Slurm log `~/scratch/hex/hex-dual-26278575.out`

## Executive summary

We trained **two student CNN families** on the same MoHex teacher JSONL: **Idris** (`ml/`, 6×64, checkpoint `best.pt`) and **Layomi** (`search/netref`, 4×32 / 6×32 / 6×48, each with `net.bin` for the C search).

On held-out games, **Layomi `b6f48` achieves the best move-matching** (`val_top1` **50%** at epoch 20; **49.6%** at the saved best checkpoint). **Idris 6×64** reaches **~45.5%** at its saved best (epoch 8) then early-stops at epoch 15. All runs learn a non-trivial policy (validation policy loss ≪ 4.8 uniform).

**Recommendation for the team:** default ship candidate **`runs/naomi-b6f48/net.bin`** (strength); speed fallback **`naomi-b4f32`**. Keep **Idris `best.pt`** only if someone owns PyTorch inference and you validate **in-game** improvement. Offline CSV alone does not favour Idris over Layomi on this run.

## Why total training time was ~7 minutes

This is **expected** for this setup, not a sign that training was skipped:

- **Small networks** and **~132k positions** (not millions).
- **Supervised distillation** over a fixed JSONL file (no self-play loop on CSF).
- **GPU** (`device cuda` in the job log).
- **Layomi:** full **20 epochs × 3 architectures** ≈ 1–2 minutes each.
- **Idris:** **15 epochs** then **early stopping** (patience 7); best weights at epoch **8**.

The original plan allowed up to 12 hours; we finished quickly because the models and data are modest.

## How to read the metrics

All runs log the same **`log.csv`** schema:

| Column | Meaning | Better |
|--------|---------|--------|
| `val_top1` | Fraction of val positions where the model’s top move = teacher’s top move | Higher |
| `val_policy` | Cross-entropy vs teacher visit distribution | Lower (uniform guess ≈ **4.8** on 121 cells) |
| `val_value` | MSE vs game result (+1 / −1 for side to move) | Lower (**&lt; ~0.8** is a useful internal heuristic) |

### Definition of `val_top1` (precise)

**What it is:** **Top-1 move match** — not KL divergence and not full-distribution match.

1. **Teacher target** from JSONL: root `visits` normalised to a probability vector `pol` (MoHex/MCTS highest-visit move = `pol.argmax()`). See `search/train_net.py` `load()` (`visits / sum`) and `ml/dataset.py` (`visits / total`).
2. **Model:** raw policy **logits** from the CNN; predicted move = `argmax` of logits (Layomi) or `argmax` of logits with illegal cells masked to −1e9 (Idris).
3. **`val_top1`:** fraction of validation positions where those two argmax cell indices agree. Logged as a float in **\[0, 1\]** (console may show `%` with one decimal).

**What it is not:** `val_policy` is the **soft** metric: mean \(-\sum_a pol(a) \log softmax(logits)_a\) over legal moves (cross-entropy / teacher KL). Training minimises that plus value MSE; **checkpoints do not use `val_top1`.**

**Code (Layomi / `train_net.py`):**

```python
# evaluate():
top1 += (logits.argmax(1) == pol.argmax(1)).sum().item()
# ...
return pl / tot, vl / tot, top1 / tot  # -> log.csv val_top1

# checkpoint:
if vp + a.value_weight * vv < best:
    torch.save(net.state_dict(), ...)
```

**Code (Idris / `ml/train.py`):** same idea; `log.csv` column `val_top1` is `policy_accuracy` from `masked_logits.argmax` vs `target_policies.argmax`.

### How checkpoints were chosen (not top-1)

- **Layomi (`train_net.py`):** save `model.pt` / final `net.bin` when **`val_policy + val_value`** improves (`value_weight=1`).
- **Idris (`ml/train.py`):** save `best.pt` when **`val_policy + val_value`** (same as `val_metrics["loss"]`) improves; early stop after 7 epochs without that improving.

So a later epoch can show **higher `val_top1`** while **worse** combined val loss — the shipped **`net.bin` is not guaranteed to be the top-1-best epoch**.

### Worked example: `naomi-b6f48` (`runs/naomi-b6f48/log.csv`)

Exact rows from CSF (job `26278575`):

| Epoch | `val_policy` | `val_value` | sum | `val_top1` (raw) | Display |
|-------|--------------|-------------|-----|------------------|---------|
| **15** (saved weights) | 1.9567789495447694 | 0.7280707600288333 | **2.68485** | 0.4946401225114854 | **49.5%** |
| 16 | 1.945387247035916 | 0.7749111999231312 | 2.72030 | 0.49632465543644716 | 49.6% |
| **20** (final epoch) | 1.9393138003385815 | 0.7823947550144167 | 2.72171 | 0.4995405819295559 | **50.0%** |

- **`model.pt` / `net.bin` come from epoch 15** (lowest `val_policy + val_value` on the run), not epoch 20.
- **49.6% vs 50.0%** is **real**, not rounding: epoch 16 `val_top1` = **0.4963…**, epoch 20 = **0.4995…** (~6530 val positions — a few dozen more correct at epoch 20).
- The earlier report table wrongly listed epoch **16** as the b6f48 checkpoint row; the correct checkpoint epoch is **15** (slightly **lower** top-1 than epoch 16 or 20).

**Cross-track caveat:** Idris masks illegal cells in the policy softmax; **absolute `val_policy`** is not directly comparable to Layomi. Prefer **`val_top1`** and **`val_value`** when comparing tracks.

**Deployment**

| Run | `net.bin` for C MoHex search |
|-----|------------------------------|
| `naomi-b4f32`, `naomi-b6f32`, `naomi-b6f48` | Yes — copy to `agents/Group018/search/net.bin` |
| `idris-6x64` | No — needs `ml` inference wiring (not in tournament path today) |

## Results matrix

### At saved best checkpoint (weights you should deploy if using that run’s primary save rule)

| Run | Track | Architecture | Best epoch | `val_top1` | `val_policy` | `val_value` | `val_policy` + `val_value` |
|-----|-------|--------------|------------|------------|--------------|-------------|----------------------------|
| idris-6x64 | Idris | 6×64 | **8** / 15 | 45.5% | 2.147 | 0.968 | 3.115 |
| naomi-b4f32 | Layomi | 4×32 | 19 / 20 | 46.4% | 2.069 | 0.705 | 2.774 |
| naomi-b6f32 | Layomi | 6×32 | 18 / 20 | 48.4% | 1.999 | 0.812 | 2.811 |
| naomi-b6f48 | Layomi | 6×48 | **15** / 20 | **49.5%** | 1.957 | 0.728 | **2.685** |

### At final training epoch

| Run | Final epoch | `val_top1` | `val_policy` | `val_value` |
|-----|-------------|------------|--------------|-------------|
| idris-6x64 | 15 | 44.3% | 2.256 | 1.001 |
| naomi-b4f32 | 20 | 46.3% | 2.069 | 0.706 |
| naomi-b6f32 | 20 | 48.5% | 1.995 | 0.820 |
| naomi-b6f48 | 20 | **50.0%** (`0.4995`) | 1.939 | 0.782 |

### Training duration per run (from `log.csv` column `seconds`)

| Run | Seconds at last epoch | Epochs completed |
|-----|------------------------|------------------|
| idris-6x64 | 144 | 15 (early stop) |
| naomi-b4f32 | 29 | 20 |
| naomi-b6f32 | 35 | 20 |
| naomi-b6f48 | 40 | 20 |

## Analysis

### 1. Policy quality (teacher move match)

- **Layomi `b6f48`** is strongest on **`val_top1`** (50% at end of training).
- **`b6f32`** is a close second (~48.5% final).
- **`b4f32`** is ~46% — viable if inference CPU time matters more than the last few percentage points of offline match.
- **Idris 6×64** plateaus around **45%**; early stopping indicates little marginal gain from more epochs on the current recipe.

### 2. Policy distribution loss

All models sit **well below 4.8** (uniform). Among Layomi runs, **wider/deeper nets improve `val_policy`** monotonically from b4f32 → b6f48.

### 3. Value head

Layomi runs end with **`val_value` ~0.71–0.82**. Idris best checkpoint **0.97** — weaker for predicting game outcome from a single forward pass. Relevant only if the team turns on **`NET_VALUE_WEIGHT`** in `config.py`; today default is rollouts-only value.

### 4. Idris vs Layomi (architecture choice)

| Factor | Layomi (search `netref`) | Idris (`ml`) |
|--------|-------------------------|--------------|
| Offline top-1 this run | **Best (b6f48)** | ~45% |
| Integration | **Ready** (`net.bin`) | PyTorch hook TBD |
| Training time this run | 20 epochs each | 15 epochs, stopped early |

Choosing Idris for production requires **engineering work** and proof in **bench games**, not just comparable or better CSV on this single run.

### 5. Suggested next steps

1. Copy **`naomi-b6f48/net.bin`** (epoch **15** weights by loss, not epoch 20 top-1) or **`b6f32`** into `agents/Group018/search/` and run internal self-play / series.
2. Tune **`NET_THRESHOLD`** (and optionally **`NET_VALUE_WEIGHT`**) with A/B vs no net.
3. **Idris:** defer or re-train after inference exists; optional ablation with rotation aug / no early stop if the team still wants parity with Layomi’s training length.

## Team meeting agenda (5–10 min)

1. Agree selection metric: **`val_top1`** vs combined val loss.
2. Confirm ship default: **`b6f48`** vs **`b6f32`** vs **`b4f32`** (accuracy vs CPU budget per `docs/SEARCH-LOG.md`).
3. Schedule **bench validation** before locking submission config.
4. Owner for **Idris inference** (if still desired) and timeline.

## Copy artifacts to your machine

```bash
scp -r csf3:~/scratch/hex/runs ./runs/csf3-20251210
scp csf3:~/scratch/hex/hex-dual-26278575.out ./runs/csf3-20251210/
```

Per run:

| Directory | Files |
|-----------|--------|
| `runs/idris-6x64/` | `best.pt`, `log.csv` |
| `runs/naomi-b4f32/` … `b6f48/` | `net.bin`, `model.pt`, `log.csv` |

To recompute “best checkpoint” rows from any `log.csv`: take the epoch that **minimizes** `val_policy + val_value`.

## Metrics audit: what is **not** logged on top-1 misses

Checked: `agents/Group018/ml/train.py`, `agents/Group018/search/train_net.py`, `agents/Group018/ml/evaluate.py` (empty), `agents/Group018/ml/dataset.py`. No other CNN eval script writes validation diagnostics.

| Question | Logged? | Coded name / location |
|----------|---------|----------------------|
| (1) CNN probability mass on teacher best move when argmax wrong | **No** | Only aggregate `policy_loss` uses full `pol` via `-(target_policies * log_probs).sum(dim=1)` in `calculate_loss` / `train_net` train loop — **not** split hit vs miss, **not** `softmax(logits)[teacher_cell]` on misses |
| (2) Rank of teacher best move in CNN sorted policy | **No** | Only `argmax` equality in `evaluate()` (`top1`) and `policy_accuracy` |
| (3) Hex distance / adjacency between predicted and teacher move | **No** | Not referenced in ML training code |
| (4) Per-position prediction dumps for offline analysis | **No** | No logits, softmax, or indices written to disk |

### What **is** logged per epoch (`log.csv`, both tracks)

| Column | Layomi (`train_net.py`) | Idris (`ml/train.py`) |
|--------|-------------------------|------------------------|
| `epoch` | yes | yes |
| `train_policy` | mean batch train CE | `policy_loss` (train) |
| `train_value` | mean batch train MSE | `value_loss` (train) |
| `val_policy` | `evaluate()` → `pl / tot` | `policy_loss` (val) |
| `val_value` | `evaluate()` → `vl / tot` | `value_loss` (val) |
| `val_top1` | `evaluate()` → `top1 / tot` | `policy_accuracy` (val) |
| `seconds` | wall clock | wall clock |

**Idris only, computed but not in `log.csv`:** `value_accuracy` (sign agreement on value head) inside `calculate_loss` / `run_epoch` — dropped when writing the CSV row.

**Console only (Idris):** same scalars as one line per epoch; no miss breakdown.

### Saved artifacts (no raw val predictions)

| File | Contents |
|------|----------|
| `model.pt` / `best.pt` | `state_dict` (+ Idris: `epoch`, `val_loss`, `model_config`) |
| `net.bin` | folded weights for C (`export_net.py`), no predictions |
| `log.csv` | one row per epoch, columns above only |

**Implication:** the ~50% top-1 **miss** mass is not characterised in training `log.csv`. Use **`scripts/csf3/eval_miss_diagnostics.py`** (run after training; no retrain).

## Miss diagnostics (post-hoc eval, 2026-12-10)

**Script:** `scripts/csf3/eval_miss_diagnostics.py`  
**CSF run:** `cd ~/scratch/hex && CUDA_VISIBLE_DEVICES= python3 scripts/csf3/eval_miss_diagnostics.py --runs-dir runs --out-csv runs/miss_diagnostics_summary.csv`  
**Summary CSV (copy):** `docs/reports/miss_diagnostics_summary.csv`

**Validation replay:** Layomi checkpoints use the same 5% game holdout as `train_net.py` (`seed=0`, `k:game` ids, two JSONL files). Idris uses `mohex_all.jsonl` and the 10% val split from `split_by_game(seed=42)` — **different val sets and sizes** (6,530 vs 13,446 positions).

**Per position (in memory):** CNN `argmax`, teacher `argmax(normalised visits)`, `softmax(logits)[teacher]`, 1-based rank of teacher. **Matches training top-1 definition** (Layomi: unmasked logits; Idris: illegal cells masked).

**Aggregates below are over top-1 misses only** (`n_miss`).

| Run | `val_top1` (replay) | `n_miss` | On misses: mass on teacher **&gt;0.3** | **0.1–0.3** | **&lt;0.1** | rank **2** | rank **3** | rank **4–5** | rank **&gt;5** | mean rank | median rank |
|-----|---------------------|----------|----------------------------------------|-------------|------------|------------|------------|----------------|-------------|-----------|-------------|
| layomi-b4f32 | 45.8% | 3538 | 4.3% | 35.5% | 60.2% | 32.1% | 16.6% | 16.8% | 34.5% | 6.59 | 4 |
| layomi-b6f32 | 47.5% | 3431 | 5.0% | 35.5% | 59.5% | 31.7% | 16.8% | 18.3% | 33.2% | 6.35 | 4 |
| layomi-b6f48 | 49.5% | 3299 | 5.1% | 35.3% | 59.5% | 31.9% | 17.0% | 18.9% | 32.3% | 6.04 | 4 |
| idris-6x64 | 45.5% | 7328 | 4.7% | 32.5% | 62.7% | 30.2% | 16.9% | 17.6% | 35.4% | 6.89 | 4 |

### Plain-language readout

1. **Wrong argmax ≠ wrong distribution.** On most misses, the CNN still puts **&lt;10%** softmax mass on MoHex’s best move (~60% of misses). Only **~4–5%** of misses have **&gt;30%** mass on the teacher move (a “near miss” in probability).
2. **Rank on misses:** The teacher move is **2nd** ~30–32% of the time and **3rd** ~17% — many errors are **one or two slots** down in the policy. **Median rank 4**, mean **~6–7** (long tail of badly ranked positions).
3. **Layomi b6f48** has the fewest misses and slightly better miss-side ranks (lowest mean rank 6.0). **Idris** matches ~45.5% top-1 but on a **larger, different** val split; miss profile is similar, slightly more **&lt;0.1** mass on teacher.
4. **No Hex board distance** is computed (not in script); “close” here means **policy rank / mass**, not spatial adjacency on the 11×11 grid.

## References

- Training plan: `docs/HEX-CSF3-TRAINING-PLAN.md`
- Data scaling: `docs/reports/HEX-CSF3-DATA-SCALING.md`
- Ablations (planned): `docs/HEX-CSF3-ABLATION-PLAN.md`
- Legacy metric notes: `docs/TRAINING-CSF3.md` §6
- C search integration: `docs/SEARCH-LOG.md` (Week 3f)