"""Train the policy/value network (search/netref.py HexNet) on self-play JSONL
and export it for the C search (search/net.bin).

    python3 -m agents.Group018.search.train_net teacher_data/*.jsonl \
        --blocks 4 --filters 32 --epochs 15 --out runs/net1

Writes runs/net1/model.pt (best state_dict by validation loss),
runs/net1/net.bin (for search/net.bin) and runs/net1/log.csv.

Targets: policy = root visit counts (normalised), value = game result for
the side to move. Data is augmented with the 180-degree rotation. 5% of games
are held out for validation.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import time

import numpy as np
import torch
import torch.nn.functional as F

from agents.Group018.search import export_net
from agents.Group018.search.netref import BLUE, CELLS, SIZE, HexNet

# canonical index of each board cell for Blue (transpose), and the 180-degree rotation
_T = np.array([(i % SIZE) * SIZE + i // SIZE for i in range(CELLS)])
_ROT = np.arange(CELLS)[::-1].copy()


def load(paths):
    """-> planes uint8 [N,2,121] (mine, theirs), policy float32 [N,121], value float32 [N], game ids."""
    rows = []
    for k, path in enumerate(paths):
        with open(path) as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    r["_g"] = f"{k}:{r['game']}"
                    rows.append(r)
    n = len(rows)
    planes = np.zeros((n, 2, CELLS), np.uint8)
    policy = np.zeros((n, CELLS), np.float32)
    value = np.zeros(n, np.float32)
    games = []
    for j, r in enumerate(rows):
        cells = np.array(r["cells"])
        visits = np.array(r["visits"], np.float32)
        me = r["to_move"]
        if me == BLUE:  # canonical: Blue sees the board transposed
            cells, visits = cells[_T], visits[_T]
        planes[j, 0] = cells == me
        planes[j, 1] = cells == 3 - me
        s = visits.sum()
        policy[j] = visits / s if s > 0 else np.eye(CELLS, dtype=np.float32)[
            _T[r["move"]] if me == BLUE else r["move"]]
        value[j] = r["result"]
        games.append(r["_g"])
    return planes, policy, value, games


def batches(idx, planes, policy, value, size, augment, device):
    for k in range(0, len(idx), size):
        b = idx[k:k + size]
        p, pol = planes[b], policy[b]
        if augment:
            flip = np.random.rand(len(b)) < 0.5
            p = np.where(flip[:, None, None], p[:, :, _ROT], p)
            pol = np.where(flip[:, None], pol[:, _ROT], pol)
        x = np.concatenate([p, np.ones((len(b), 1, CELLS), np.uint8)], axis=1)
        x = torch.from_numpy(x.astype(np.float32)).view(-1, 3, SIZE, SIZE).to(device)
        yield x, torch.from_numpy(pol).to(device), torch.from_numpy(value[b]).to(device)


def evaluate(net, idx, data, device, size=2048):
    """Validation metrics for log.csv.

    Teacher policy ``pol`` is normalised MCTS/MoHex root visits (``visits / sum(visits)``
    in ``load()``). ``val_top1`` is **not** KL divergence: it is the fraction of positions
    where ``logits.argmax(1) == pol.argmax(1)`` (CNN top move vs teacher's highest-visit
    move). Ties in visits: ``argmax`` picks the first maximal index.

    ``val_policy`` is mean cross-entropy ``-(pol * log_softmax(logits)).sum(1)`` (full
    distribution). Checkpoints save when ``val_policy + value_weight * val_value``
    improves — **not** when ``val_top1`` improves.
    """
    net.eval()
    tot = pl = vl = top1 = 0.0
    with torch.no_grad():
        for x, pol, val in batches(idx, *data, size, False, device):
            logits, v = net(x)
            pl += -(pol * F.log_softmax(logits, 1)).sum(1).sum().item()
            vl += F.mse_loss(v, val, reduction="sum").item()
            top1 += (logits.argmax(1) == pol.argmax(1)).sum().item()
            tot += len(x)
    return pl / tot, vl / tot, top1 / tot


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("jsonl", nargs="+")
    ap.add_argument("--blocks", type=int, default=4)
    ap.add_argument("--filters", type=int, default=32)
    ap.add_argument("--value-hidden", type=int, default=64)
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--batch", type=int, default=512)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--wd", type=float, default=1e-4)
    ap.add_argument("--value-weight", type=float, default=1.0)
    ap.add_argument("--out", default="runs/net")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument(
        "--train-fraction",
        type=float,
        default=1.0,
        help="random fraction of training positions after val holdout (1.0 = all train)",
    )
    a = ap.parse_args(argv)

    random.seed(a.seed)
    np.random.seed(a.seed)
    torch.manual_seed(a.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    os.makedirs(a.out, exist_ok=True)

    t0 = time.time()
    planes, policy, value, games = load(a.jsonl)
    ids = sorted(set(games))
    random.shuffle(ids)
    held = set(ids[: max(1, len(ids) // 20)])
    val_idx = np.array([i for i, g in enumerate(games) if g in held])
    train_idx = np.array([i for i, g in enumerate(games) if g not in held])
    n_train_full = len(train_idx)
    if a.train_fraction < 1.0:
        if not 0 < a.train_fraction <= 1:
            raise ValueError("train-fraction must be in (0, 1]")
        n_keep = max(1, int(n_train_full * a.train_fraction))
        rng = np.random.default_rng(a.seed)
        train_idx = rng.choice(train_idx, size=n_keep, replace=False)
    data = (planes, policy, value)
    print(f"{len(games)} positions from {len(ids)} games ({len(train_idx)} train of {n_train_full}, "
          f"frac={a.train_fraction}, {len(val_idx)} val), "
          f"loaded in {time.time() - t0:.0f} s, device {device}", flush=True)
    with open(os.path.join(a.out, "scaling_meta.txt"), "w") as mf:
        mf.write(f"n_train={len(train_idx)}\nn_train_full={n_train_full}\n")
        mf.write(f"n_val={len(val_idx)}\nn_total={len(games)}\n")
        mf.write(f"train_fraction={a.train_fraction}\nseed={a.seed}\n")

    net = HexNet(a.blocks, a.filters, a.value_hidden).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=a.wd)
    steps = a.epochs * ((len(train_idx) + a.batch - 1) // a.batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=steps)
    best = float("inf")
    with open(os.path.join(a.out, "log.csv"), "w", newline="") as logf:
        log = csv.writer(logf)
        log.writerow(["epoch", "train_policy", "train_value", "val_policy", "val_value", "val_top1", "seconds"])
        for epoch in range(1, a.epochs + 1):
            net.train()
            np.random.shuffle(train_idx)
            n = tp = tv = 0.0
            for x, pol, val in batches(train_idx, *data, a.batch, True, device):
                logits, v = net(x)
                lp = -(pol * F.log_softmax(logits, 1)).sum(1).mean()
                lv = F.mse_loss(v, val)
                loss = lp + a.value_weight * lv
                opt.zero_grad()
                loss.backward()
                opt.step()
                sched.step()
                n += len(x)
                tp += lp.item() * len(x)
                tv += lv.item() * len(x)
            vp, vv, top1 = evaluate(net, val_idx, data, device)
            log.writerow([epoch, tp / n, tv / n, vp, vv, top1, round(time.time() - t0)])
            logf.flush()
            print(f"epoch {epoch}: train policy {tp / n:.3f} value {tv / n:.3f} | "
                  f"val policy {vp:.3f} value {vv:.3f} top-1 {top1:.1%}", flush=True)
            if vp + a.value_weight * vv < best:
                best = vp + a.value_weight * vv
                torch.save(net.state_dict(), os.path.join(a.out, "model.pt"))

    net.load_state_dict(torch.load(os.path.join(a.out, "model.pt"), map_location=device))
    export_net.export(net.cpu(), os.path.join(a.out, "net.bin"))
    print(f"best model -> {a.out}/model.pt and {a.out}/net.bin (copy net.bin to agents/Group018/search/)")


if __name__ == "__main__":
    main()
