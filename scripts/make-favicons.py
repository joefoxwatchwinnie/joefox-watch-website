#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从品牌 logo 生成规范的 favicon 全套图标。
规范依据 Google Search favicon 抓取要求：
  - 正方形，>= 48x48（推荐 48 的整数倍）
  - 白底不透明（透明底在深色模式下可能不可见）
  - 主体占画面 80% 左右，16px 下仍可辨认
用法：python3 scripts/make-favicons.py
"""
import os
from PIL import Image
import numpy as np

SRC = "public/uploads/brand/joefox-logo-red.png"
OUT = "public"
MASTER = 1024
FILL = 0.84          # 图形高度占画布比例
RED = (255, 0, 0)


def extract_mark(path):
    """裁出 logo 上方的红色图形（文字在下方，用竖向位置切开）。"""
    im = Image.open(path).convert("RGBA")
    a = np.array(im)
    r, g, b, al = a[:, :, 0].astype(int), a[:, :, 1].astype(int), a[:, :, 2].astype(int), a[:, :, 3]
    red = (r > 110) & (g < 120) & (b < 120) & (al > 25)
    if not red.any():
        raise SystemExit("未找到红色图形")
    ys, xs = np.where(red)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    # 若红色区域与文字框重叠（部分图），取中间切分点
    h = y1 - y0
    crop = im.crop((x0, y0, x1 + 1, y0 + int(h * 0.98) + 1))
    return crop


def build_master(mark):
    """把图形居中放到白色正方形画布上，返回 1024 主图。"""
    canvas = Image.new("RGB", (MASTER, MASTER), (255, 255, 255))
    target_h = int(MASTER * FILL)
    ratio = target_h / mark.height
    w, h = max(1, round(mark.width * ratio)), target_h
    m = mark.resize((w, h), Image.LANCZOS)
    canvas.paste(m, ((MASTER - w) // 2, (MASTER - h) // 2), m)
    return canvas


def main():
    mark = extract_mark(SRC)
    master = build_master(mark)
    master.save(os.path.join(OUT, "_icon-master.png"))

    sizes = {"favicon-16.png": 16, "favicon-32.png": 32, "favicon-48.png": 48,
             "favicon-96.png": 96, "favicon-192.png": 192, "favicon-512.png": 512,
             "apple-touch-icon.png": 180}
    for name, s in sizes.items():
        img = master.resize((s, s), Image.LANCZOS)
        # 强制去掉 alpha，避免透明底
        img.convert("RGB").save(os.path.join(OUT, name), optimize=True)
        print(f"{name:24s} {s}x{s}")

    # 多尺寸 .ico（16/32/48），Google 与旧浏览器都从根目录 /favicon.ico 兜底
    ico = master.resize((48, 48), Image.LANCZOS)
    ico.save(os.path.join(OUT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
    print("favicon.ico              16/32/48 多尺寸")

    os.remove(os.path.join(OUT, "_icon-master.png"))


if __name__ == "__main__":
    main()
