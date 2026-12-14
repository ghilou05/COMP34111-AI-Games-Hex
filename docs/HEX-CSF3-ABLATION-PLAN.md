# CSF3 CNN ablation plan (Group 018)

**Pack index:** [HEX-CSF3-README.md](./HEX-CSF3-README.md) · **Baseline:** [reports/HEX-CSF3-CNN-RESULTS.md](./reports/HEX-CSF3-CNN-RESULTS.md) · **Scaling:** [reports/HEX-CSF3-DATA-SCALING.md](./reports/HEX-CSF3-DATA-SCALING.md) · **More data:** [reports/MOHEX-BATCH-CSF3-FEASIBILITY.md](./reports/MOHEX-BATCH-CSF3-FEASIBILITY.md)

**Data-scaling takeaway (job `26284706`):** `val_top1` rises monotonically from 10%→100% train subsample; **100% final (~49.9%) still above 50% run’s best-at-subset** — **capacity not data-saturated** on current ~132k positions. **Team decision:** whether to spend CPU walltime on ~1M MoHex JSONL before or in parallel with GPU ablations below.

**Context:** Layomi `train_net.py` + `net.bin` is the ship path; full dual train ≈ **7–10 min** on one GPU. Policy is already **soft CE** on normalised MoHex visits (AlphaZero-style targets), not one-hot top-move only. **`val_top1` ~50%** on 11×11 with ~132k positions is in line with Hex CNN literature at smaller scale (Gao et al. report **~54.8%** top-1 on **13×13** with **~1M** positions and **8×128** nets — [IEEE TG 2017 / move prediction Hex](https://doi.org/10.1109/tg.2017.2785042)).

**Goal:** Screen improvements with **controlled ablations** (one change per run), then a **second pass** combining winners. Automate via **one Slurm job** (sequential runs on one GPU) or a **job array** if queue policy allows parallel GPUs.

---

## Research-backed levers (what literature supports)

| Lever | Evidence | Relevance to us |
|-------|----------|-----------------|
| **Teacher = normalised visit counts** | AlphaZero pseudocode & [AI SE consensus](https://ai.stackexchange.com/questions/32696/what-is-a-policy-training-target-in-alphazero): distill **π ∝ visits**, not argmax one-hot | Already in `train_net.py` / `ml/train.py` |
| **Do not over-sharpen static training targets** | Same SE answer: overly deterministic **policy targets** hurt exploration in **self-play** loops | We use **fixed** MoHex JSONL — mild **sharpening (α > 1 on visits)** for argmax/top-k is a standard *distillation* knob (test, don’t assume) |
| **180° board augmentation** | Gao et al.: 50% rotate position + label; Hex symmetric under 180° | Layomi: **on** (`batches augment=True`). Idris: **off** — high-priority ablation |
| **Depth / width** | Gao Table II: deeper/wider → higher move accuracy (diminishing returns) | b4f32 → b6f48 helped our CSV; **6×64** next if CPU inference OK (`SEARCH-LOG`) |
| **More teacher data** | Gao: ~1M pairs from 15k games; we have ~132k / 3k games | Cheap if MoHex self-play time is available (`mohex_selfplay.py`) |
| **Top-k accuracy matters for search** | Gao Fig 7: top-8 ≫ 90% on 13×13; MoHex-CNN uses net as **prior** | Matches our miss study: many errors are **rank 2–3** — worth optimising rank, not only argmax |
| **Checkpoint metric** | Practice in LCZero/KataGo: multiple heads / targets — pick deployment weights by the metric you use at play time | We save on **val_policy + val_value**; **b6f48** had **better top-1 at epoch 20** than saved epoch **15** |

**Lower priority / not first ablations:** hex-only conv lattices (Gao follow-ups), bridge input planes (Gao 9-plane gain — needs encoding change), pure value-heavy checkpoint (we barely use `NET_VALUE_WEIGHT` today).

---

## How to run ablations (methodology)

### Principles

1. **One factor per run** (true ablation). Keep: same JSONL, same `seed` for split, same epochs unless the ablation *is* epoch count.
2. **Fixed primary metrics** (log after each run):
   - `val_top1`, `val_policy`, `val_value` from `log.csv` (best epoch **and** final epoch).
   - Post-hoc: `scripts/csf3/eval_miss_diagnostics.py` → `miss_rank_eq_2`, `miss_mass_lt_0_1`, etc.
3. **Baseline run** every batch (re-tie to current production config) — catches data / environment drift.
4. **Two-phase strategy** (cheap training):
   - **Phase A — Screen:** ~8–12 single-factor runs on **Layomi b6f48 only** (~15–25 min GPU total).
   - **Phase B — Combine:** 2–4 runs stacking **only** Phase A winners (e.g. best checkpoint rule + aug + α).
5. **Idris track:** only ablate after Layomi winners frozen (different encoding / integration) unless team commits to `ml` inference.

### Sequential vs job array on CSF

| Approach | When |
|----------|------|
| **One `sbatch`, sequential `python …` calls** | Default: one GPU, one queue slot, predictable walltime (~2–4 h for 12× ~10 min). Extend `#SBATCH -t`. |
| **`#SBATCH -a 0-N` job array** | If `QOSGrpGRES` allows **N concurrent GPU jobs** — faster wall clock, same science. |
| **Factorial grid** | **Avoid** until winners known — confounds which change helped. |

**Recommendation:** `scripts/csf3/train-ablation.sbatch` — sequential Phase A on **gpuL**, append results to `runs/ablation_manifest.csv` (run id, flags, paths, best `val_top1`).

---

## Phase A — Ablation menu (Layomi `search/train_net.py`, b6×48, 20 epochs)

Baseline:  
`python3 -m agents.Group018.search.train_net $DATA --blocks 6 --filters 48 --epochs 20 --out runs/abl-baseline-b6f48`

| ID | Change | Implementation sketch | Expected signal | Risk |
|----|--------|----------------------|-----------------|------|
| **A0** | **Baseline** | current code | — | — |
| **A1** | **Checkpoint by `val_top1`** | save extra `model_top1.pt` when `val_top1` improves; export `net.bin` from both; compare diag | **Top-1 ↑** without retraining recipe change | Two files to bench |
| **A2** | **Train 30 epochs** | `--epochs 30` | Top-1 ↑ if underfit; flat if saturated | Minutes more |
| **A3** | **Teacher sharpen α=1.5** | in `load()`, `pol = pol**α / pol**α.sum()` | Top-1 ↑, rank-2 on misses ↑; val_policy may worsen if too sharp | Too sharp → brittle |
| **A4** | **Teacher sharpen α=2.0** | same | Stronger argmax pressure | Same |
| **A5** | **Drop low-entropy teachers** | skip positions with `H(pol) > threshold` (uniform visits) | Cleaner gradients | Less data |
| **A6** | **6×64 width** | `--filters 64` | Gao-like capacity ↑ | **CPU ms/eval** ↑ — bench before ship |
| **A7** | **Value weight 0.25** for checkpoint only | save when `vp + 0.25*vv` min | Policy-focused weights | Value head ignored in pick |
| **A8** | **Seed / split sanity** | `--seed 1` vs `0` | Variance estimate | Not an “improvement” |
| **A9** | *(optional)* **Aux rank loss** | add `λ * ReLU(margin - (logit_teacher - logit_pred))` on batch | Miss rank 2/3 ↑ | Needs code + tune λ |

**After each run:**  
`CUDA_VISIBLE_DEVICES= python3 scripts/csf3/eval_miss_diagnostics.py` with `--runs-dir` pointing at that `out` folder (or single-run wrapper).

**Selection rule:** Promote changes that improve **`val_top1` (replay)** and/or **`miss_rank_eq_2 + miss_rank_eq_3`** without blowing `val_policy` past baseline; confirm with **self-play**, not CSV alone.

---

## Phase B — Combine winners (example)

If A1 + A3 + A2 win individually:

1. `abl-combo-b6f48-ep30-a1.5-top1ckpt` — single train run.
2. Compare to baseline in **games** with `net.bin` in C search.

---

## Phase C — Data & Idris (separate batch or week-2)

| ID | Change | Notes |
|----|--------|-------|
| **C1** | **2× JSONL** (new MoHex self-play) | Research: Gao-scale data helps; long CPU on CSF login or local |
| **C2** | **Idris + 180° aug** | `ml/dataset.py` / train loop |
| **C3** | **Idris, disable early stop, 20 ep** | Fair comparison to Layomi |
| **C4** | **Unify val split** | one `split.json` for both trainers — science hygiene |

---

## One-batch Slurm outline (`train-ablation.sbatch`)

```bash
#SBATCH -t 0-04:00
#SBATCH -J hex-abl
# … module load, hexenv, cd ~/scratch/hex …

DATA="teacher_data/mohex.jsonl teacher_data/mohex2.jsonl"
MANIFEST=runs/ablation_manifest.csv
echo "run_id,out_dir,val_top1_note" > "$MANIFEST"

run_abl() {
  local id="$1"; shift
  python3 -m agents.Group018.search.train_net "$@" 
  # parse log.csv best val_top1; echo "$id",... >> "$MANIFEST"
  CUDA_VISIBLE_DEVICES= python3 scripts/csf3/eval_miss_diagnostics.py --runs-dir "$(dirname $3)" ...
}

run_abl A0-baseline $DATA --blocks 6 --filters 48 --epochs 20 --out runs/abl-A0-b6f48
# A2, A3, … each with distinct --out runs/abl-A*
```

**Manifest → report:** sort by `val_top1`; update `docs/reports/HEX-CSF3-CNN-RESULTS.md` with ablation table.

**Do not** fold untested Idris + Layomi + data + architecture changes into one training command — you cannot attribute gains.

---

## What “success” looks like

| Metric | Modest win | Strong win |
|--------|------------|------------|
| `val_top1` (Layomi val) | **+1–2 pp** | **+3–5 pp** (toward Gao-scale at 11×11) |
| `miss_rank_eq_2` on misses | **+2–3 pp** | **+5 pp** |
| `miss_mass_lt_0_1` | **↓** (teacher mass on misses) | fewer “confidently wrong” tails |
| **Bot games** | — | required before changing default `net.bin` |

---

## References

- Gao, Hayward, Müller — move prediction CNN Hex ([DOI 10.1109/TG.2017.2785042](https://doi.org/10.1109/tg.2017.2785042))
- AlphaZero policy targets ([AI Stack Exchange](https://ai.stackexchange.com/questions/32696/what-is-a-policy-training-target-in-alphazero))
- Project: `agents/Group018/search/train_net.py`, `agents/Group018/ml/train.py`, `scripts/csf3/train-dual.sbatch`, `scripts/csf3/eval_miss_diagnostics.py`