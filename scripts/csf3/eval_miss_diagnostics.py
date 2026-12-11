#!/usr/bin/env python3
"""Validation miss diagnostics for CSF3 CNN checkpoints (no training).

Replays the same val positions as training and aggregates, on top-1 misses only:
  - softmax mass on the teacher's best move
  - rank of teacher move in CNN policy
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.Group018.ml.dataset import load_records, split_by_game
from agents.Group018.ml.encoding import encode_board
from agents.Group018.ml.model import HexNet as IdrisHexNet
from agents.Group018.search.netref import BLUE, CELLS, SIZE, HexNet as LayomiHexNet

_T = np.array([(i % SIZE) * SIZE + i // SIZE for i in range(CELLS)])


def layomi_load_policies(paths: list[str], seed: int = 0):
    """Match search/train_net.py load + 5% game holdout val indices."""
    rows = []
    games = []
    policies = []
    for k, path in enumerate(paths):
        with open(path) as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                gid = f"{k}:{r['game']}"
                cells = np.array(r["cells"])
                visits = np.array(r["visits"], np.float32)
                me = r["to_move"]
                if me == BLUE:
                    cells, visits = cells[_T], visits[_T]
                s = visits.sum()
                pol = visits / s if s > 0 else 0.0
                planes = np.zeros((2, CELLS), np.uint8)
                planes[0] = cells == me
                planes[1] = cells == 3 - me
                x = np.concatenate([planes, np.ones((1, CELLS), np.uint8)], axis=0)
                x = x.astype(np.float32).reshape(3, SIZE, SIZE)
                rows.append(x)
                policies.append(pol.astype(np.float32))
                games.append(gid)
    policies = np.stack(policies)
    ids = sorted(set(games))
    rng = random.Random(seed)
    shuffled = list(ids)
    rng.shuffle(shuffled)
    held = set(shuffled[: max(1, len(shuffled) // 20)])
    val_idx = [i for i, g in enumerate(games) if g in held]
    return rows, policies, val_idx


def idris_val_records(all_jsonl: str, seed: int = 42):
    """Match ml/train.py: split_by_game 80/10/10, validation partition."""
    records = load_records(all_jsonl)
    _train, val_set, _test = split_by_game(records, seed=seed)
    return val_set.records


@torch.no_grad()
def layomi_forward_batch(net, xs: torch.Tensor):
    logits, _v = net(xs)
    return logits


@torch.no_grad()
def idris_forward_batch(net, states: torch.Tensor):
    logits, _ = net(states)
    occupied = (states[:, 0] + states[:, 1] > 0).flatten(1)
    masked = logits.masked_fill(occupied, -1e9)
    return masked


def ranks_from_probs(probs: np.ndarray, teacher_cells: np.ndarray) -> np.ndarray:
    """1-based rank of teacher cell per row (1 = highest prob)."""
    order = np.argsort(-probs, axis=1)
    ranks = np.empty(len(teacher_cells), dtype=np.int64)
    for i, t in enumerate(teacher_cells):
        pos = np.where(order[i] == t)[0]
        ranks[i] = int(pos[0]) + 1 if len(pos) else 121
    return ranks


def diagnose_probs(probs: np.ndarray, teacher_cells: np.ndarray, pred_cells: np.ndarray):
    n = len(teacher_cells)
    mass_teacher = probs[np.arange(n), teacher_cells]
    hits = pred_cells == teacher_cells
    misses = ~hits
    n_miss = int(misses.sum())
    out = {
        "n_val": n,
        "val_top1": float(hits.mean()),
        "n_miss": n_miss,
    }
    if n_miss == 0:
        return out
    m = mass_teacher[misses]
    r = ranks_from_probs(probs[misses], teacher_cells[misses])
    out["miss_mass_gt_0_3"] = float((m > 0.3).mean())
    out["miss_mass_0_1_to_0_3"] = float(((m >= 0.1) & (m <= 0.3)).mean())
    out["miss_mass_lt_0_1"] = float((m < 0.1).mean())
    out["miss_rank_eq_2"] = float((r == 2).mean())
    out["miss_rank_eq_3"] = float((r == 3).mean())
    out["miss_rank_4_or_5"] = float(((r >= 4) & (r <= 5)).mean())
    out["miss_rank_gt_5"] = float((r > 5).mean())
    out["miss_rank_mean"] = float(r.mean())
    out["miss_rank_median"] = float(np.median(r))
    out["mean_mass_teacher_on_miss"] = float(m.mean())
    return out


def run_layomi(
    name: str,
    ckpt: Path,
    blocks: int,
    filters: int,
    jsonl_paths: list[str],
    device: torch.device,
    batch: int,
):
    xs, policies, val_idx = layomi_load_policies(jsonl_paths)
    net = LayomiHexNet(blocks, filters).to(device)
    net.load_state_dict(torch.load(ckpt, map_location=device))
    net.eval()

    all_probs = []
    teachers = []
    preds = []
    for start in range(0, len(val_idx), batch):
        idx = val_idx[start : start + batch]
        xb = torch.from_numpy(np.stack([xs[i] for i in idx])).to(device)
        logits = layomi_forward_batch(net, xb)
        probs = F.softmax(logits, dim=1).cpu().numpy()
        pol = policies[idx]
        teacher = pol.argmax(axis=1)
        pred = logits.argmax(dim=1).cpu().numpy()
        all_probs.append(probs)
        teachers.append(teacher)
        preds.append(pred)
    probs = np.concatenate(all_probs)
    teacher_cells = np.concatenate(teachers)
    pred_cells = np.concatenate(preds)
    stats = diagnose_probs(probs, teacher_cells, pred_cells)
    stats["run"] = name
    stats["track"] = "layomi"
    stats["checkpoint"] = str(ckpt)
    return stats


def run_idris(name: str, ckpt: Path, all_jsonl: str, device: torch.device, batch: int):
    records = idris_val_records(all_jsonl)
    ck = torch.load(ckpt, map_location=device)
    cfg = ck.get("model_config", {"channels": 64, "num_blocks": 6, "board_size": 11})
    net = IdrisHexNet(
        board_size=cfg["board_size"],
        channels=cfg["channels"],
        num_blocks=cfg["num_blocks"],
    ).to(device)
    net.load_state_dict(ck["model_state_dict"])
    net.eval()

    probs_list = []
    teachers = []
    preds = []
    for start in range(0, len(records), batch):
        chunk = records[start : start + batch]
        states = torch.stack([encode_board(r["cells"], r["to_move"]) for r in chunk]).to(device)
        visits = np.array([r["visits"] for r in chunk], dtype=np.float32)
        pol = visits / visits.sum(axis=1, keepdims=True)
        teacher = pol.argmax(axis=1)
        logits = idris_forward_batch(net, states)
        probs = F.softmax(logits, dim=1).cpu().numpy()
        pred = logits.argmax(dim=1).cpu().numpy()
        probs_list.append(probs)
        teachers.append(teacher)
        preds.append(pred)
    probs = np.concatenate(probs_list)
    teacher_cells = np.concatenate(teachers)
    pred_cells = np.concatenate(preds)
    stats = diagnose_probs(probs, teacher_cells, pred_cells)
    stats["run"] = name
    stats["track"] = "idris"
    stats["checkpoint"] = str(ckpt)
    return stats


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs-dir", type=Path, default=Path("runs"))
    p.add_argument(
        "--layomi-data",
        nargs="+",
        default=["teacher_data/mohex.jsonl", "teacher_data/mohex2.jsonl"],
    )
    p.add_argument("--idris-data", default="teacher_data/mohex_all.jsonl")
    p.add_argument("--out-csv", type=Path, default=Path("runs/miss_diagnostics_summary.csv"))
    p.add_argument("--batch", type=int, default=512)
    args = p.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    runs = args.runs_dir
    specs = [
        ("layomi-b4f32", "layomi", runs / "naomi-b4f32" / "model.pt", 4, 32),
        ("layomi-b6f32", "layomi", runs / "naomi-b6f32" / "model.pt", 6, 32),
        ("layomi-b6f48", "layomi", runs / "naomi-b6f48" / "model.pt", 6, 48),
        ("idris-6x64", "idris", runs / "idris-6x64" / "best.pt", 0, 0),
    ]

    rows = []
    for name, track, ckpt, blocks, filters in specs:
        if not ckpt.is_file():
            print(f"skip {name}: missing {ckpt}", flush=True)
            continue
        print(f"eval {name} ...", flush=True)
        if track == "layomi":
            st = run_layomi(name, ckpt, blocks, filters, args.layomi_data, device, args.batch)
        else:
            st = run_idris(name, ckpt, args.idris_data, device, args.batch)
        rows.append(st)
        print(
            f"  val_top1={st['val_top1']:.1%} n_miss={st['n_miss']} "
            f"miss_mass>0.3={st.get('miss_mass_gt_0_3', 0):.1%}",
            flush=True,
        )

    if not rows:
        raise SystemExit("no checkpoints evaluated")

    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = sorted({k for r in rows for k in r})
    with open(args.out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {args.out_csv}", flush=True)


if __name__ == "__main__":
    main()