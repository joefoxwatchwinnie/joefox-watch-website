#!/usr/bin/env python3
"""对 bbox 法失败的页：渲染色卡区域，用连通域切分出每只表。"""
import pymupdf, json, os
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

PDF = '/Users/cc/Desktop/cc/目录（更新中）/网站【JOEFOX】price-Dual-Movement Watches Catalog.pdf'
OUT = '/tmp/pdf-colors'
doc = pymupdf.open(PDF)
pages = json.load(open('/tmp/pdf-pages.json'))
report = json.load(open('/tmp/pdf-colors/report.json'))
failed = [r for r in report if not r['ok']]

def split_watches(im):
    """连通域切分，返回按阅读顺序的 bbox 列表（原图坐标）。"""
    a = np.asarray(im.convert('L'))
    mask = a < 249
    lab, n = ndimage.label(mask)
    boxes = []
    for sl in ndimage.find_objects(lab):
        if sl is None: continue
        h = sl[0].stop - sl[0].start; w = sl[1].stop - sl[1].start
        if w < 80 or h < 120: continue
        if h < 0.22 * a.shape[0]: continue  # 排除文字行
        if h / w > 3 or w / h > 3: continue
        boxes.append((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
    # 相近 bbox 合并（同一只表的多个部件）: 若两框中心距离近且重叠则合并
    def merge(boxes):
        changed = True
        while changed:
            changed = False
            out = []
            used = [False]*len(boxes)
            for i in range(len(boxes)):
                if used[i]: continue
                x0,y0,x1,y1 = boxes[i]
                for j in range(i+1, len(boxes)):
                    if used[j]: continue
                    a0,b0,a1,b1 = boxes[j]
                    # 中心距
                    cx0,cy0 = (x0+x1)/2,(y0+y1)/2
                    cx1,cy1 = (a0+a1)/2,(b0+b1)/2
                    if abs(cx0-cx1) < max(x1-x0,a1-a0)*0.5 and abs(cy0-cy1) < max(y1-y0,b1-b0)*0.55:
                        x0,y0,x1,y1 = min(x0,a0),min(y0,b0),max(x1,a1),max(y1,b1)
                        used[j] = True; changed = True
                out.append((x0,y0,x1,y1)); used[i] = True
            if changed: boxes = out
        return out
    boxes = merge(boxes)
    # 阅读顺序：y 聚类行(45px 容差)再 x
    boxes.sort(key=lambda b: (round(b[1]/45), b[0]))
    return boxes

for r in failed:
    pg = doc[r['page']]
    model, expect = r['model'], r['expect']
    zone = pymupdf.Rect(0, 655, 565, 1096)
    z = 4.2
    pix = pg.get_pixmap(matrix=pymupdf.Matrix(z, z), clip=zone, alpha=False)
    im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    boxes = split_watches(im)
    ok = len(boxes) == expect
    print(('OK ' if ok else '!! '), r['page'], model, 'expect', expect, 'split', len(boxes))
    for n, (x0, y0, x1, y1) in enumerate(boxes, 1):
        pad = int(0.04 * max(x1-x0, y1-y0))
        c = im.crop((max(0,x0-pad), max(0,y0-pad), min(im.width,x1+pad), min(im.height,y1+pad)))
        scale = 1600 / c.height
        nw = round(c.width * scale); nh = 1600
        if nw > 1200:
            scale = 1200 / c.width; nw, nh = 1200, round(c.height * scale)
        big = c.resize((nw, nh), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=2))
        canvas = Image.new('RGB', (1200, 1600), 'white')
        canvas.paste(big, ((1200-nw)//2, (1600-nh)//2))
        canvas.save(f'{OUT}/{model}-t{n:02d}.jpg', quality=88)
