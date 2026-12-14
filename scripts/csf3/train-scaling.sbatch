#!/bin/bash --login
#SBATCH -p gpuL
#SBATCH -G 1
#SBATCH -n 8
#SBATCH -t 0-02:00
#SBATCH -J hex-scaling
#SBATCH -o hex-scaling-%j.out

module purge
module load libs/cuda/12.8.1
source ~/hexenv/bin/activate
cd ~/scratch/hex

DATA="teacher_data/mohex.jsonl teacher_data/mohex2.jsonl"
COMMON="--blocks 6 --filters 48 --epochs 20 --seed 0 --batch 512"
SUMMARY=runs/scaling_summary.csv
rm -f "$SUMMARY"

for frac in 0.10 0.25 0.50 1.00; do
  pct=$(python3 -c "print(int(float('$frac')*100))")
  out="runs/scaling-b6f48-pct${pct}"
  echo "=== train fraction ${frac} -> ${out} ==="
  python3 -m agents.Group018.search.train_net $DATA $COMMON \
    --train-fraction "$frac" --out "$out"
  python3 scripts/csf3/scaling_log_summary.py --label "pct${pct}" --frac "$frac" \
    --run-dir "$out" --append "$SUMMARY"
done

echo "=== scaling complete ==="
cat "$SUMMARY"
python3 scripts/csf3/scaling_fit.py "$SUMMARY"