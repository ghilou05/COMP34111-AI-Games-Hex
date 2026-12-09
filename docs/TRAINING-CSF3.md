# Training Group 18's Hex network on CSF3

This guide is for running our network training on the University of
Manchester CSF3 GPUs. You need nothing from us except two data files: all the
code is in the repository.

## What you are training

Our Hex bot is a fast Monte Carlo tree search written in C. A small neural
network tells the search which moves look promising (policy) and who is
winning (value). You train that network on positions from self-play games and
send back one file, `net.bin`, which the bot loads.

- Network: `agents/Group018/search/netref.py` (`HexNet`, a small ResNet).
- Training script: `agents/Group018/search/train_net.py`.
- Output: `runs/<name>/net.bin` (the bot's network), `model.pt` (PyTorch
  weights), `log.csv` (losses per epoch).

## 1. What you need

- A CSF3 account with GPU access.
- The repository, branch `feat/search-mohex`:
  `https://github.com/ghilou05/COMP34111-AI-Games-Hex`
- The training data (zipped JSONL, sent separately):
  - `sp_c.jsonl`: about 55,000 positions from our own search
  - `mohex.jsonl`: about 150,000 positions from MoHex self-play

Do not use `selfplay.jsonl` or `selfplay_11805.jsonl`. Their move targets are
almost uniform, so the network learns nothing from them.

## 2. Set up on CSF3 (once)

Log in (on campus, or with the university VPN, GlobalProtect):

```bash
ssh <your-username>@csf3.itservices.manchester.ac.uk
```

Get the code and a Python environment:

```bash
cd ~/scratch            # or wherever you keep project files
git clone -b feat/search-mohex https://github.com/ghilou05/COMP34111-AI-Games-Hex.git hex
cd hex
module purge
module load libs/cuda/12.8.1
python3 -m venv ~/hexenv
source ~/hexenv/bin/activate
pip install --upgrade pip
pip install torch numpy
```

From your own computer, copy the data up (unzip first):

```bash
scp sp_c.jsonl mohex.jsonl <your-username>@csf3.itservices.manchester.ac.uk:~/scratch/hex/teacher_data/
```

(`mkdir -p ~/scratch/hex/teacher_data` on CSF3 first if it doesn't exist.)

## 3. Quick check (2 minutes, on the login node, no GPU)

Make sure everything runs before using GPU time:

```bash
cd ~/scratch/hex
source ~/hexenv/bin/activate
head -2000 teacher_data/sp_c.jsonl > /tmp/small.jsonl
python3 -m agents.Group018.search.train_net /tmp/small.jsonl --epochs 1 --out runs/smoke
```

It should print one epoch line and `best model -> runs/smoke/...`.

## 4. The GPU job

Save as `train.sbatch` in `~/scratch/hex`:

```bash
#!/bin/bash --login
#SBATCH -p gpuL              # L40S GPUs (gpuA = A100 80GB also fine)
#SBATCH -G 1                 # 1 GPU
#SBATCH -n 8                 # CPU cores for loading data
#SBATCH -t 0-6               # 6 hours is plenty
#SBATCH -J hexnet
#SBATCH -o hexnet-%j.out

module purge
module load libs/cuda/12.8.1
source ~/hexenv/bin/activate
cd ~/scratch/hex

DATA="teacher_data/sp_c.jsonl teacher_data/mohex.jsonl"

# Three sizes, smallest first. Each takes roughly 10-40 minutes on one GPU.
python3 -m agents.Group018.search.train_net $DATA --blocks 4 --filters 32 --epochs 20 --out runs/b4f32
python3 -m agents.Group018.search.train_net $DATA --blocks 6 --filters 32 --epochs 20 --out runs/b6f32
python3 -m agents.Group018.search.train_net $DATA --blocks 6 --filters 48 --epochs 20 --out runs/b6f48
```

Submit and watch:

```bash
sbatch train.sbatch
squeue -u $USER            # is it queued / running?
tail -f hexnet-<jobid>.out # live progress, one line per epoch
```

If a partition name is rejected, check the current list on the CSF3 GPU jobs
page (https://ri.itservices.manchester.ac.uk/csf3/batch/gpu-jobs/).

## 5. What to send back

For each run, the folder `runs/b4f32/`, `runs/b6f32/`, `runs/b6f48/`, with
these files:

- `net.bin` (this is what the bot uses)
- `log.csv`
- `model.pt`

Copy them down with
`scp -r <user>@csf3.itservices.manchester.ac.uk:~/scratch/hex/runs ./`,
zip them, and send them to Leeko.

## 6. Reading `log.csv` (is the network any good?)

Each epoch reports:

| Column | Meaning | Good sign |
|---|---|---|
| `val_policy` | how well it predicts the teacher's moves on unseen games (lower is better) | falls well below 4.8, the uniform guess |
| `val_top1` | how often its top move is the teacher's top move | 30%+ is useful, 40%+ is strong |
| `val_value` | error predicting the winner, 0 = perfect, 1 = coin flip | falls below about 0.8 |
| `train_value` vs `val_value` | the gap between them | a big gap means memorising: more data or fewer epochs |

## 7. Troubleshooting

- `CUDA available: False` / `device cpu` in the first line: the job didn't get
  a GPU. Check the `#SBATCH -p` and `-G 1` lines.
- Out of GPU memory: add `--batch 256`.
- `ModuleNotFoundError: agents`: run from the repository root (`~/scratch/hex`).
- Job waits in the queue for a long time: try the other GPU partition.

## How the bot uses the result

Leeko copies the chosen `net.bin` into `agents/Group018/search/`. The bot
loads it at start-up, and the C search uses its move probabilities at the
root and at busy nodes (`NET_THRESHOLD`). Its value can also be blended with
the rollouts (`NET_VALUE_WEIGHT`). The sizes above stay fast enough on the
marking machine's CPUs: 4x32 costs about 0.7 ms per evaluation.
