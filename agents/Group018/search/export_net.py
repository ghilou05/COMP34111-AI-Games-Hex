"""Export a trained HexNet (search/netref.py) to search/net.bin for the C search.

BatchNorm is folded into the convolution before it, so the C code only runs
convolutions, ReLUs and linear layers.

    python3 -m agents.Group018.search.export_net model.pt --blocks 4 --filters 32

File format (little-endian): magic "HXN1", int32 blocks, filters,
value_hidden, then float32 arrays in this order:
  stem W[f,3,3,3] b[f]; per block: c1 W[f,f,3,3] b[f], c2 W[f,f,3,3] b[f];
  policy conv W[2,f] b[2]; policy fc W[121,242] b[121];
  value conv W[1,f] b[1]; value fc1 W[h,121] b[h]; value fc2 W[1,h] b[1].
"""

from __future__ import annotations

import argparse
import os
import struct

import torch

from agents.Group018.search.netref import HexNet

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "net.bin")


def fold(conv, bn):
    w = conv.weight.detach()
    scale = bn.weight.detach() / torch.sqrt(bn.running_var + bn.eps)
    b = bn.bias.detach() - bn.running_mean * scale
    if conv.bias is not None:
        b = b + conv.bias.detach() * scale
    return w * scale.view(-1, 1, 1, 1), b


def export(net: HexNet, path=OUT):
    net.eval()
    arrays = [fold(net.stem, net.stem_bn)]
    for blk in net.res:
        arrays += [fold(blk.c1, blk.b1), fold(blk.c2, blk.b2)]
    arrays += [fold(net.p_conv, net.p_bn), (net.p_fc.weight.detach(), net.p_fc.bias.detach()),
               fold(net.v_conv, net.v_bn), (net.v_fc1.weight.detach(), net.v_fc1.bias.detach()),
               (net.v_fc2.weight.detach(), net.v_fc2.bias.detach())]
    with open(path, "wb") as f:
        f.write(b"HXN1" + struct.pack("<3i", net.blocks, net.filters, net.value_hidden))
        for w, b in arrays:
            f.write(w.float().contiguous().numpy().tobytes())
            f.write(b.float().contiguous().numpy().tobytes())
    return path


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("state_dict")
    p.add_argument("--blocks", type=int, default=4)
    p.add_argument("--filters", type=int, default=32)
    p.add_argument("--value-hidden", type=int, default=64)
    p.add_argument("--out", default=OUT)
    a = p.parse_args(argv)
    net = HexNet(a.blocks, a.filters, a.value_hidden)
    net.load_state_dict(torch.load(a.state_dict, map_location="cpu"))
    print("wrote", export(net, a.out))


if __name__ == "__main__":
    main()
