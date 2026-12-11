# CSF3 Hex CNN work — team review pack (Group 018)

**Branch:** `feat/csf3-hex-training` · **Last updated:** 2026-12-10

This folder documents **supervised distillation** of MoHex teacher JSONL into student CNNs on CSF3, follow-up **data-scaling** evidence, and **feasibility** of growing the teacher set on the cluster.

## Narrative (read in order)

1. **[HEX-CSF3-TRAINING-PLAN.md](./HEX-CSF3-TRAINING-PLAN.md)** — What we ran: dual-track Idris (`ml/`) + Layomi (`search/netref`), data paths, Slurm scripts, checklist (**executed** on CSF).
2. **[reports/HEX-CSF3-CNN-RESULTS.md](./reports/HEX-CSF3-CNN-RESULTS.md)** — **Baseline results** (job `26278575`): metrics, checkpoint semantics, ship candidate **`naomi-b6f48/net.bin`**, miss diagnostics.
3. **[reports/HEX-CSF3-DATA-SCALING.md](./reports/HEX-CSF3-DATA-SCALING.md)** — **Subset experiment** (job `26284706`): 10 / 25 / 50 / 100% train data, fixed val → **monotonic top-1 gains; still climbing at 100%** (~+9.6 pp per 10× data in log-fit). Summary table: [scaling_summary.csv](./reports/scaling_summary.csv).
4. **[reports/MOHEX-BATCH-CSF3-FEASIBILITY.md](./reports/MOHEX-BATCH-CSF3-FEASIBILITY.md)** — **Research only:** headless MoHex via `mohex_selfplay.py`, ~1M positions ≈ 23k games, ~2 days on 8 CPUs; **blocker = build `mohex` on CSF**.
5. **[HEX-CSF3-ABLATION-PLAN.md](./HEX-CSF3-ABLATION-PLAN.md)** — **Next GPU batch:** controlled Layomi ablations (not yet run); **C1** (more JSONL) depends on team go/no-go on MoHex generation.

## Open team decision

| Option | Upside | Cost |
|--------|--------|------|
| **Invest in ~1M MoHex positions** | Scaling curve says data still helps at b6×48; aligns with Gao-scale literature | Build Benzene once; **~40–55 h** CPU (8 workers, 1 s/move) or job array; quality vs `--time` |
| **Defer; run ablations on 132k** | Faster iteration on architecture / loss / checkpoint rules | May leave top-1 on the table until data grows |

**Recommendation from evidence so far:** treat **more teacher data** as high leverage **if** someone owns the one-time `mohex` build + a 100-game pilot; parallel **Phase A ablations** on current JSONL while deciding.

## Repo artifacts (this PR)

| Path | Role |
|------|------|
| `scripts/csf3/train-dual.sbatch` | Baseline dual-track GPU job |
| `scripts/csf3/train-scaling.sbatch` | Data-fraction scaling sweep |
| `scripts/csf3/scaling_log_summary.py` | Collect `log.csv` → `scaling_summary.csv` |
| `scripts/csf3/scaling_fit.py` | OLS `val_top1` vs log₁₀(`n_train`) |
| `scripts/csf3/eval_miss_diagnostics.py` | Post-hoc top-1 miss audit |
| `agents/Group018/search/train_net.py` | `--train-fraction`, `scaling_meta.txt` |
| `agents/Group018/bench/mohex_selfplay.py` | MoHex GTP → JSONL (generation not run on CSF yet) |
| `agents/Group018/ml/train.py`, `ml/__init__.py` | Idris train fixes (`log.csv`, import guard) |

**Data:** teacher JSONL ships separately (`data/mohex_all.zip` — not committed; unzip to `teacher_data/` on CSF). See [data/README.md](../data/README.md).

## CSF layout (Hex only)

```text
~/scratch/hex/          # this repo
~/hexenv/               # PyTorch venv
~/scratch/hex/runs/     # checkpoints (on cluster; optional scp home)
```

Do not use paths under `~/comp30030-mirage-ablation` for this work.