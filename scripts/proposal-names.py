#!/usr/bin/env python3
"""对 PDF 色卡图生成颜色名提案（分类器+规则），生成核验蒙太奇。"""
import json, os, math
import numpy as np
from PIL import Image, ImageDraw

OUT = '/tmp/pdf-colors'
report = json.load(open(f'{OUT}/report.json'))

def classify_img(im):
    im2 = im.copy(); im2.thumbnail((220, 220))
    a = np.asarray(im2).astype(np.float32) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(-1); mn = a.min(-1)
    v = mx
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    d = np.maximum(mx - mn, 1e-6)
    hue = np.zeros_like(mx)
    m = mx == r; hue[m] = ((g - b)[m] / d[m]) % 6
    m = mx == g; hue[m] = ((b - r)[m] / d[m]) + 2
    m = mx == b; hue[m] = ((r - g)[m] / d[m]) + 4
    hue = hue * 60
    mask = (mx < 0.92) | (s > 0.18)
    if mask.sum() < 40: return 'White'
    hh, ss, vv = hue[mask], s[mask], v[mask]
    n = mask.sum()
    gold  = (hh >= 28) & (hh <= 62) & (ss > 0.35) & (vv > 0.25)
    rose  = (((hh >= 335) | (hh <= 24)) & (ss > 0.22) & (ss < 0.62) & (vv > 0.45))
    blue  = (hh >= 185) & (hh <= 262) & (ss > 0.30)
    black = vv < 0.22
    silver= (ss < 0.16) & (vv > 0.45)
    red   = ((hh < 14) | (hh > 344)) & (ss > 0.55) & (vv > 0.25)
    green = (hh >= 63) & (hh <= 165) & (ss > 0.22)
    orange= (hh >= 14) & (hh < 40) & (ss > 0.45) & (vv > 0.35)
    yellow= (hh >= 40) & (hh < 63) & (ss > 0.35)
    pink  = (((hh >= 300) | (hh <= 345)) & (ss > 0.15) & (vv > 0.55))
    fg, fr, fb, fk, fs = gold.sum()/n, rose.sum()/n, blue.sum()/n, black.sum()/n, silver.sum()/n
    fR, fG, fO, fY, fP = red.sum()/n, green.sum()/n, orange.sum()/n, yellow.sum()/n, pink.sum()/n
    if fk > 0.45: return 'Black'
    if fR > 0.30: return 'Red'
    if fO > 0.30: return 'Orange'
    if fY > 0.30: return 'Yellow'
    if fb > 0.30: return 'Blue'
    if fG > 0.30: return 'Green'
    if fP > 0.30: return 'Pink'
    if fg > 0.10 and fs > 0.10 and fg / max(fg + fs, 1e-6) > 0.15: return 'Two-Tone Gold'
    if fr > 0.10 and fs > 0.10 and fr / max(fr + fs, 1e-6) > 0.15: return 'Two-Tone Rose Gold'
    if fg > 0.25: return 'Gold'
    if fr > 0.25: return 'Rose Gold'
    if fs > 0.40: return 'Silver'
    if fk > 0.28: return 'Black'
    return 'Other'

props = {}
for r in report:
    model = r['model']
    items = []
    for i in range(1, r['found'] + 1):
        f = f'{OUT}/{model}-t{i:02d}.jpg'
        if not os.path.exists(f): items.append('MISS'); continue
        items.append(classify_img(Image.open(f)))
    props[model] = items
json.dump(props, open(f'{OUT}/proposals.json', 'w'), ensure_ascii=False, indent=1)

# 蒙太奇：每页 5 个模型行
models = [r['model'] for r in report]
TW, TH = 118, 158
per = 5
pages = math.ceil(len(models) / per)
for pg in range(pages):
    chunk = models[pg * per:(pg + 1) * per]
    maxc = max(len(props[m]) for m in chunk)
    W = maxc * (TW + 6) + 210
    sheet = Image.new('RGB', (W, len(chunk) * (TH + 30) + 10), 'white')
    dr = ImageDraw.Draw(sheet)
    for j, m in enumerate(chunk):
        y = j * (TH + 30) + 8
        dr.text((6, y + TH // 2 - 20), m, fill='black')
        dr.text((6, y + TH // 2), f"n={len(props[m])}", fill='blue')
        for i, name in enumerate(props[m]):
            x = 200 + i * (TW + 6)
            f = f'{OUT}/{m}-t{i+1:02d}.jpg'
            if os.path.exists(f):
                t = Image.open(f); t.thumbnail((TW, TH))
                sheet.paste(t, (x, y))
            dr.text((x, y + TH + 3), f'{i+1} {name[:11]}', fill='red')
    sheet.save(f'{OUT}/prop{pg+1}.jpg', quality=87)
print('sheets:', pages)
