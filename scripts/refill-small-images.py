# -*- coding: utf-8 -*-
"""切图类产品图统一重排：裁掉大片留白，把手表放大到占 3:4 画布高度 86%，LANCZOS+锐化。
默认报告模式只输出蒙太奇 /tmp/refill-check/；--apply 才覆盖写 public/uploads/products/。
原图备份到 scripts/.backup-refill/。
"""
import json, os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
D = 'public/uploads/products/'

# 不处理的旧拼合大图（无页面引用，避免误放大整张拼图）
EXCLUDE = {
    '2106-main.jpg', '2106B-main.jpg', '2106C-main.jpg', '2106E-main.jpg',
}
TARGET_W, TARGET_H, FILL = 1200, 1600, 0.86


def refill(path):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im.convert('L'))
    mask = a < 245
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    pw, ph = int((x1 - x0) * 0.04), int((y1 - y0) * 0.04)
    cell = im.crop((max(0, x0 - pw), max(0, y0 - ph), min(im.width, x1 + pw), min(im.height, y1 + ph)))
    scale = (TARGET_H * FILL) / cell.height
    scale = min(scale, (TARGET_W * 0.94) / cell.width)
    nw, nh = round(cell.width * scale), round(cell.height * scale)
    big = cell.resize((nw, nh), Image.LANCZOS)
    big = big.filter(ImageFilter.UnsharpMask(radius=2.2, percent=120, threshold=2))
    canvas = Image.new('RGB', (TARGET_W, TARGET_H), 'white')
    canvas.paste(big, ((TARGET_W - nw) // 2, (TARGET_H - nh) // 2))
    return canvas


def main():
    apply = '--apply' in sys.argv
    todo = [n for n in json.load(open('/tmp/refill-list.json')) if n not in EXCLUDE]
    print(f'待处理 {len(todo)} 张')
    os.makedirs('/tmp/refill-check', exist_ok=True)
    if apply:
        os.makedirs('scripts/.backup-refill', exist_ok=True)
    for idx, name in enumerate(sorted(todo), 1):
        src = D + name
        out = refill(src)
        if out is None:
            print('SKIP(空)', name)
            continue
        if apply:
            bkp = 'scripts/.backup-refill/' + name
            if not os.path.exists(bkp):
                os.replace(src, bkp)
            out.save(src, quality=90)
        out.thumbnail((240, 320))
        out.save(f'/tmp/refill-check/{name}', quality=80)
        if idx % 20 == 0:
            print(f'进度 {idx}/{len(todo)}', flush=True)
    # 蒙太奇
    files = sorted(os.listdir('/tmp/refill-check'))
    cols, cw, ch = 12, 250, 340
    rows = math.ceil(len(files) / cols)
    sheet = Image.new('RGB', (cols * cw, rows * ch), 'white')
    d = ImageDraw.Draw(sheet)
    for i, n in enumerate(files):
        t = Image.open('/tmp/refill-check/' + n)
        r, c = divmod(i, cols)
        sheet.paste(t, (c * cw + 5, r * ch + 5))
        d.text((c * cw + 8, r * ch + 8), n.replace('.jpg', ''), fill='red')
    sheet.save('/tmp/refill-check/_montage.jpg', quality=85)
    print('蒙太奇: /tmp/refill-check/_montage.jpg')


if __name__ == '__main__':
    main()
