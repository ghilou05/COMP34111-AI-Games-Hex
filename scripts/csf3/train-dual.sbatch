#!/bin/bash --login
#SBATCH -p gpuL
#SBATCH -G 1
#SBATCH -n 8
#SBATCH -t 0-12:00
#SBATCH -J hex-dual-cnn
#SBATCH -o hex-dual-%j.out

module purge
module load libs/cuda/12.8.1
source ~/hexenv/bin/activate
cd ~/scratch/hex

DATA="teacher_data/mohex.jsonl teacher_data/mohex2.jsonl"
ALL="teacher_data/mohex_all.jsonl"

if [[ ! -f "$ALL" ]]; then
  cat teacher_data/mohex.jsonl teacher_data/mohex2.jsonl > "$ALL"
fi

echo "=== Track A: Idris ml/train (6x64) ==="
python3 -m agents.Group018.ml.train \
  --data "$ALL" \
  --output runs/idris-6x64/best.pt \
  --epochs 50 \
  --batch-size 128

echo "=== Track B: Layomi netref sweep ==="
python3 -m agents.Group018.search.train_net $DATA --blocks 4 --filters 32 --epochs 20 --out runs/naomi-b4f32
python3 -m agents.Group018.search.train_net $DATA --blocks 6 --filters 32 --epochs 20 --out runs/naomi-b6f32
python3 -m agents.Group018.search.train_net $DATA --blocks 6 --filters 48 --epochs 20 --out runs/naomi-b6f48

echo "=== Done ==="