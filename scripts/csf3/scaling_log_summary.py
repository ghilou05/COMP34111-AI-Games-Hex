#!/usr/bin/env python3
"""Append one row to scaling_summary.csv from a train_net run directory."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--label", required=True)
    p.add_argument("--frac", type=float, required=True)
    p.add_argument("--run-dir", type=Path, required=True)
    p.add_argument("--append", type=Path, required=True)
    args = p.parse_args()

    meta = {}
    meta_path = args.run_dir / "scaling_meta.txt"
    if meta_path.is_file():
        for line in meta_path.read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                meta[k] = v

    rows = list(csv.DictReader(open(args.run_dir / "log.csv")))
    if not rows:
        raise SystemExit(f"no log.csv in {args.run_dir}")

    def comb(r):
        return float(r["val_policy"]) + float(r["val_value"])

    best = min(rows, key=comb)
    final = rows[-1]
    row = {
        "label": args.label,
        "train_fraction": args.frac,
        "n_train": meta.get("n_train", ""),
        "n_val": meta.get("n_val", ""),
        "val_top1_best_ckpt": best["val_top1"],
        "val_top1_final": final["val_top1"],
        "val_loss_best_ckpt": str(comb(best)),
        "val_policy_best": best["val_policy"],
        "val_value_best": best["val_value"],
        "best_epoch": best["epoch"],
        "final_epoch": final["epoch"],
        "out_dir": str(args.run_dir),
    }

    write_header = not args.append.is_file() or args.append.stat().st_size == 0
    with open(args.append, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if write_header:
            w.writeheader()
        w.writerow(row)
    print(row)


if __name__ == "__main__":
    main()