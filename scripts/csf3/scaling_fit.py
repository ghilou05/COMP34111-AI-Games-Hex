#!/usr/bin/env python3
"""Linear fit val_top1_final vs log10(n_train) for scaling summary CSV."""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path


def main():
    path = Path(sys.argv[1])
    rows = list(csv.DictReader(open(path)))
    pts = []
    for r in rows:
        n = int(r["n_train"])
        y = float(r["val_top1_final"])
        pts.append((math.log10(n), y, r["label"], n))
    if len(pts) < 2:
        print("need >= 2 points")
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs) or 1e-9
    slope = num / den
    intercept = my - slope * mx
    print("\nval_top1_final vs log10(n_train):")
    for x, y, lab, n in sorted(pts, key=lambda t: t[0]):
        print(f"  {lab:8s} n_train={n:6d}  log10(n)={x:.3f}  val_top1={y:.4f}")
    print(f"\nOLS fit: val_top1 ≈ {intercept:.4f} + {slope:.4f} * log10(n_train)")
    print(f"  slope {slope:.4f} => +{slope:.3f} top-1 per 10x data (if linear holds)")
    if pts[-1][1] > pts[-2][1]:
        print("  100% final top-1 > 50% run => curve still climbing at full data")
    else:
        print("  check if 100% beats 50% — may be flattening or noise")


if __name__ == "__main__":
    main()