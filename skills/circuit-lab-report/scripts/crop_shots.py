#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""裁掉 Multisim 电路截图四周的空白，保留接地符号和示波器探线。

用法：
    python crop_shots.py 输入.png -o 输出.png
    python crop_shots.py 输入目录 -o 输出目录 --pad 30

原理：按小块（默认 12px）统计非背景像素密度，超过阈值的小块视为有内容，
取这些块的边界后四周留 pad 像素。直接按像素极值找边界会被窗口边框误判，
所以必须用块密度。
"""

import argparse
import os
import sys

try:
    from PIL import Image
    import numpy as np
except ImportError:
    raise SystemExit("需要 Pillow 和 numpy：pip install pillow numpy -i https://mirrors.aliyun.com/pypi/simple/")


def crop_one(src, dst, pad=30, block=12, threshold=25):
    im = Image.open(src).convert("RGB")
    w, h = im.size
    a = np.array(im).astype(int)
    mx = a.max(axis=2)
    mn = a.min(axis=2)
    # 深色线条或高饱和颜色的像素算"有内容"
    ink = ((mx < 110) | ((mx - mn) > 80)).astype(np.int32)

    hh, ww = h // block, w // block
    blocks = ink[:hh * block, :ww * block].reshape(hh, block, ww, block).sum(axis=(1, 3))
    mask = blocks >= threshold
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        im.save(dst)
        return im.size

    y0, y1 = ys.min() * block, (ys.max() + 1) * block
    x0, x1 = xs.min() * block, (xs.max() + 1) * block
    box = (max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad))
    out = im.crop(box)
    out.save(dst)
    return out.size


def main():
    ap = argparse.ArgumentParser(description="裁剪电路截图空白")
    ap.add_argument("src", help="图片文件或目录")
    ap.add_argument("-o", "--out", required=True, help="输出文件或目录")
    ap.add_argument("--pad", type=int, default=30)
    ap.add_argument("--block", type=int, default=12)
    ap.add_argument("--threshold", type=int, default=25)
    args = ap.parse_args()

    if os.path.isdir(args.src):
        os.makedirs(args.out, exist_ok=True)
        files = [f for f in os.listdir(args.src) if f.lower().endswith((".png", ".jpg", ".jpeg"))]
        for fn in files:
            size = crop_one(os.path.join(args.src, fn), os.path.join(args.out, fn),
                            args.pad, args.block, args.threshold)
            print("%-40s -> %dx%d" % (fn, size[0], size[1]))
    else:
        size = crop_one(args.src, args.out, args.pad, args.block, args.threshold)
        print("%s -> %dx%d" % (args.out, size[0], size[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
