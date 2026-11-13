#!/usr/bin/env python3
"""从 price-Dual-Movement PDF 按区域渲染抽取每页色卡缩略图，标准化 3:4 白底 1200x1600。"""
import pymupdf, json, os
from PIL import Image, ImageFilter

PDF = '/Users/cc/Desktop/cc/目录（更新中）/网站【JOEFOX】price-Dual-Movement Watches Catalog.pdf'
OUT = '/tmp/pdf-colors'
os.makedirs(OUT, exist_ok=True)
doc = pymupdf.open(PDF)
pages = json.load(open('/tmp/pdf-pages.json'))

def thumbs_on_page(pg):
    res = []
    for inf in pg.get_image_info(xrefs=True):
        r = inf['bbox']
        dw, dh = r[2]-r[0], r[3]-r[1]
        if not (80 <= dw <= 220 and 130 <= dh <= 320):
            continue
        ar = dh / max(dw, 1)
        if not (1.15 <= ar <= 1.9):
            continue
        if inf['width'] < 400:  # 小图标（源图很小）
            continue
        res.append((r[0], r[1], r[2], r[3]))
    res.sort(key=lambda t: (round(t[1]/45), t[0]))
    return res

report = []
for pstr, info in pages.items():
    pg = doc[int(pstr)]
    model, expect = info['model'], info['colors']
    thumbs = thumbs_on_page(pg)
    saved = []
    for n, (x0, y0, x1, y1) in enumerate(thumbs, 1):
        z = 1600 / (y1 - y0)
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(z, z), clip=pymupdf.Rect(x0, y0, x1, y1), alpha=False)
        im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        # 标准化 3:4 1200x1600 白底
        scale = 1600 / im.height
        nw = round(im.width * scale)
        nh = 1600
        if nw > 1200:
            scale = 1200 / im.width
            nw, nh = 1200, round(im.height * scale)
        big = im.resize((nw, nh), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=2))
        canvas = Image.new('RGB', (1200, 1600), 'white')
        canvas.paste(big, ((1200-nw)//2, (1600-nh)//2))
        f = f'{OUT}/{model}-t{n:02d}.jpg'
        canvas.save(f, quality=88)
        saved.append(os.path.basename(f))
    ok = len(thumbs) == expect
    report.append({'page': int(pstr), 'model': model, 'expect': expect, 'found': len(thumbs), 'ok': ok})
json.dump(report, open('/tmp/pdf-colors/report.json', 'w'), ensure_ascii=False, indent=1)
bad = [r for r in report if not r['ok']]
for r in report:
    print(('OK ' if r['ok'] else '!! '), r['page'], r['model'], 'expect', r['expect'], 'found', r['found'])
print('异常页数:', len(bad), [r['model'] for r in bad])
