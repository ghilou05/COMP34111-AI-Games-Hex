"""Reference policy/value network for Group 18 (PyTorch).

An AlphaZero-style ResNet, small enough to run inside the C search on CPU.
The C core (search/csrc/hexcore.c, "neural network" section) implements the
same forward pass, so a network of this class trained in PyTorch can be
exported with search/export_net.py and used by the search.

Input (canonical, from the side to move's point of view): Blue positions are
transposed and colours swapped, so the network always plays "Red, joining
top to bottom". 3 planes of 11x11:
    0: my stones, 1: opponent stones, 2: all ones (marks the board edge,
    since convolutions pad with zeros).
Outputs: policy logits (121, canonical cells) and value in [-1, 1] for the
side to move.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

SIZE = 11
CELLS = SIZE * SIZE
RED, BLUE = 1, 2


def encode(cells, to_move):
    """Flat cells (0/1/2) -> canonical 3x11x11 float tensor."""
    me, them = to_move, 3 - to_move
    x = torch.zeros(3, SIZE, SIZE)
    x[2] = 1.0
    for i, c in enumerate(cells):
        if c == 0:
            continue
        r, col = divmod(i, SIZE)
        if to_move == BLUE:
            r, col = col, r
        x[0 if c == me else 1, r, col] = 1.0
    return x


def canonical_cell(cell, to_move):
    """Board cell -> network output index (and back: it is its own inverse)."""
    if to_move == RED:
        return cell
    r, c = divmod(cell, SIZE)
    return c * SIZE + r


class ResBlock(nn.Module):
    def __init__(self, f):
        super().__init__()
        self.c1 = nn.Conv2d(f, f, 3, padding=1, bias=False)
        self.b1 = nn.BatchNorm2d(f)
        self.c2 = nn.Conv2d(f, f, 3, padding=1, bias=False)
        self.b2 = nn.BatchNorm2d(f)

    def forward(self, x):
        y = F.relu(self.b1(self.c1(x)))
        y = self.b2(self.c2(y))
        return F.relu(x + y)


class HexNet(nn.Module):
    def __init__(self, blocks=4, filters=32, value_hidden=64):
        super().__init__()
        self.blocks, self.filters, self.value_hidden = blocks, filters, value_hidden
        self.stem = nn.Conv2d(3, filters, 3, padding=1, bias=False)
        self.stem_bn = nn.BatchNorm2d(filters)
        self.res = nn.ModuleList([ResBlock(filters) for _ in range(blocks)])
        self.p_conv = nn.Conv2d(filters, 2, 1, bias=False)
        self.p_bn = nn.BatchNorm2d(2)
        self.p_fc = nn.Linear(2 * CELLS, CELLS)
        self.v_conv = nn.Conv2d(filters, 1, 1, bias=False)
        self.v_bn = nn.BatchNorm2d(1)
        self.v_fc1 = nn.Linear(CELLS, value_hidden)
        self.v_fc2 = nn.Linear(value_hidden, 1)

    def forward(self, x):
        x = F.relu(self.stem_bn(self.stem(x)))
        for b in self.res:
            x = b(x)
        p = F.relu(self.p_bn(self.p_conv(x))).flatten(1)
        p = self.p_fc(p)
        v = F.relu(self.v_bn(self.v_conv(x))).flatten(1)
        v = torch.tanh(self.v_fc2(F.relu(self.v_fc1(v))))
        return p, v.squeeze(1)
