# Data scaling experiment — Layomi b6×48 (CSF job `26284706`)

**Doc pack:** [HEX-CSF3-README.md](../HEX-CSF3-README.md) · **Baseline:** [HEX-CSF3-CNN-RESULTS.md](./HEX-CSF3-CNN-RESULTS.md) · **If we add data:** [MOHEX-BATCH-CSF3-FEASIBILITY.md](./MOHEX-BATCH-CSF3-FEASIBILITY.md)

**Date:** 2026-12-10 · **Elapsed:** 3 min 39 s (four runs, one GPU)  
**Trainer:** `agents/Group018/search/train_net.py` · **Data:** `mohex.jsonl` + `mohex2.jsonl`  
**Config (fixed):** 6×48, 20 epochs, seed 0, batch 512, 5% game val holdout, rotation aug on  
**Method:** `--train-fraction` subsamples **training positions only** (val 6,530 fixed); fractions 10 / 25 / 50 / 100%.

## Results

| Train % | `n_train` | `n_val` | `val_top1` (best ckpt) | `val_top1` (final ep20) | `val_loss` best (`vp+vv`) | `val_policy` best | `val_value` best |
|---------|-----------|---------|------------------------|-------------------------|---------------------------|-------------------|------------------|
| 10% | 12,570 | 6,530 | 40.2% | **40.4%** | 3.287 | 2.531 | 0.756 |
| 25% | 31,427 | 6,530 | 44.2% | **44.6%** | 2.918 | 2.226 | 0.693 |
| 50% | 62,854 | 6,530 | 46.3% | **47.5%** | 2.778 | 2.112 | 0.666 |
| 100% | 125,708 | 6,530 | 49.7% | **49.9%** | 2.687 | 1.924 | 0.763 |

Artifacts: `~/scratch/hex/runs/scaling-b6f48-pct{10,25,50,100}/` · summary `runs/scaling_summary.csv`

## `val_top1` vs log₁₀(`n_train`)

| Label | log₁₀(`n_train`) | `val_top1` final |
|-------|------------------|------------------|
| 10% | 4.099 | 0.4037 |
| 25% | 4.497 | 0.4458 |
| 50% | 4.798 | 0.4750 |
| 100% | 5.099 | 0.4989 |

**OLS fit (final epoch top-1):**  
`val_top1 ≈ 0.013 + 0.096 × log10(n_train)`  
→ about **+9.6 percentage points top-1 per 10× training data** over this range (linear log fit; illustrative).

## Interpretation

- **Monotonic:** more training data improves both **top-1** and **best val loss** at every step; no plateau within 10%→100%.
- **Still climbing at 100%:** final epoch 100% (**49.9%**) **>** 50% run (**47.5%**); epoch 20 curves for 100% still near best — **more MoHex JSONL is likely to help** before capacity saturates.
- **100% run** matches prior dual-run b6f48 (~50% final top-1); small differences from shuffle / GPU nondeterminism.
- **Loss vs accuracy:** `val_policy` keeps improving with data; `val_value` at best checkpoint is noisier (not the scaling bottleneck for top-1).

## Team conclusion

**More MoHex teacher JSONL is justified** before declaring the b6×48 student saturated. Extrapolating the log-linear fit is illustrative only; the decisive observation is **no plateau** through 100% of the current corpus. **Go/no-go** on generating ~1M positions: cost and build steps in [MOHEX-BATCH-CSF3-FEASIBILITY.md](./MOHEX-BATCH-CSF3-FEASIBILITY.md); GPU ablations in [HEX-CSF3-ABLATION-PLAN.md](../HEX-CSF3-ABLATION-PLAN.md) can run in parallel on existing data.

**Committed summary:** [scaling_summary.csv](./scaling_summary.csv) (mirrors CSF `runs/scaling_summary.csv`).

## Reproduce

```bash
cd ~/scratch/hex
sbatch scripts/csf3/train-scaling.sbatch
python3 scripts/csf3/scaling_fit.py runs/scaling_summary.csv
```