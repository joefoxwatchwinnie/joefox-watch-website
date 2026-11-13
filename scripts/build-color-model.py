# -*- coding: utf-8 -*-
"""分析产品色卡图：清理边缘残片 + 提取表带/表壳/表盘颜色。

用法:
  python3 build-color-model.py --analyze   # 只出报告 /tmp/color-analysis.json
  python3 build-color-model.py --clean     # 清理残片覆盖原图（先备份）
"""
import json, os, sys, shutil
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
IMGDIR = 'public/uploads/products'
BACKUP = 'data/backup-before-clean'

BUCKETS = ['silver', 'gold', 'rose-gold', 'two-tone-gold', 'blue', 'black',
           'white', 'green', 'red', 'orange', 'brown', 'pink', 'yellow', 'grey', 'other']


def hexof(rgb):
    return '#%02X%02X%02X' % tuple(int(max(0, min(255, x))) for x in rgb)


def load_mask(fp):
    a = np.asarray(Image.open(fp).convert('RGB')).astype(int)
    mask = (255 - a.min(axis=2)) > 18
    return a, mask


def main_bbox(mask):
    lab, cnt = ndimage.label(mask)
    if cnt == 0:
        return None, None, None
    sizes = ndimage.sum(mask, lab, range(1, cnt + 1))
    k = int(np.argmax(sizes)) + 1
    sl = ndimage.find_objects(lab)[k - 1]
    return lab, k, (sl[0].start, sl[0].stop, sl[1].start, sl[1].stop)


def cleanup(a, mask, lab, kmain, bbox):
    """只保留主体连通域及其紧邻碎片，其余涂白。返回修改后的数组与新掩码。"""
    H, W = mask.shape
    r0, r1, c0, c1 = bbox
    hr, wc = r1 - r0, c1 - c0
    pad_r, pad_c = int(hr * 0.03), int(wc * 0.03)
    keep = np.zeros_like(mask)
    keep[max(0, r0 - pad_r):min(H, r1 + pad_r), max(0, c0 - pad_c):min(W, c1 + pad_c)] = True
    removed = mask & ~keep
    out = a.copy()
    out[removed] = [255, 255, 255]
    return out, mask & keep, int(removed.sum())


def regions(r0, r1, c0, c1):
    H, W = r1 - r0, c1 - c0
    strap_top = (r0 + int(H * 0.02), r0 + int(H * 0.15), c0 + int(W * 0.30), c0 + int(W * 0.70))
    strap_bot = (r0 + int(H * 0.85), r1 - int(H * 0.02), c0 + int(W * 0.30), c0 + int(W * 0.70))
    # 表盘：竖直方向最宽处附近
    dial = (r0 + int(H * 0.38), r0 + int(H * 0.62), c0 + int(W * 0.36), c0 + int(W * 0.64))
    # 表壳外圈（用于取主色）
    case = (r0 + int(H * 0.30), r0 + int(H * 0.70), c0 + int(W * 0.12), c0 + int(W * 0.88))
    return strap_top, strap_bot, dial, case


def hsv_stats(px):
    f = px.astype(float) / 255.0
    mx = f.max(axis=1); mn = f.min(axis=1)
    v = mx
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = f[:, 0], f[:, 1], f[:, 2]
    d = mx - mn + 1e-9
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, s, v


def classify(px):
    if len(px) == 0:
        return dict(bucket='other', frac={}, hex='#CCCCCC')
    h, s, v = hsv_stats(px)
    f = {}
    f['silver'] = float(((s < 0.16) & (v > 0.55)).mean())
    f['gold'] = float(((h > 32) & (h < 65) & (s > 0.22) & (v > 0.30)).mean())
    f['rose-gold'] = float(((h >= 4) & (h <= 32) & (s > 0.14) & (v > 0.28)).mean())
    f['blue'] = float(((h > 185) & (h < 260) & (s > 0.22) & (v > 0.15)).mean())
    f['black'] = float(((v < 0.38) & (s < 0.55)).mean())
    f['white'] = float(((v > 0.90) & (s < 0.10)).mean())
    f['green'] = float(((h > 65) & (h < 175) & (s > 0.20) & (v > 0.15)).mean())
    f['red'] = float((((h <= 4) | (h >= 345)) & (s > 0.35) & (v > 0.20)).mean())
    f['orange'] = float(((h > 15) & (h <= 32) & (s > 0.45) & (v > 0.45)).mean())
    f['brown'] = float(((h > 15) & (h < 45) & (s > 0.20) & (v <= 0.55)).mean())
    f['pink'] = float(((h > 300) & (h < 345) & (s > 0.15) & (v > 0.55)).mean())
    f['yellow'] = float(((h > 45) & (h <= 65) & (s > 0.45) & (v > 0.6)).mean())
    bucket = max(f.items(), key=lambda kv: kv[1])[0]
    # 间金：银 + 金 都占不小比例
    if f['silver'] > 0.30 and f['gold'] > 0.12:
        bucket = 'two-tone-gold'
    if bucket == 'white' and f['silver'] > 0.5:
        bucket = 'silver'
    med = np.median(px, axis=0)
    return dict(bucket=bucket, frac={k: round(v, 3) for k, v in f.items()}, hex=hexof(med))


def strip_median(a, mask, box):
    r0, r1, c0, c1 = box
    reg = a[r0:r1, c0:c1]; m = mask[r0:r1, c0:c1]
    px = reg[m]
    if len(px) < 50:
        return None, None
    return px, np.median(px, axis=0)


def analyze(fp):
    a, mask = load_mask(fp)
    lab, kmain, bbox = main_bbox(mask)
    if lab is None:
        return None
    out, newmask, removed = cleanup(a, mask, lab, kmain, bbox)
    r0, r1, c0, c1 = bbox
    st, sb, dl, cs = regions(r0, r1, c0, c1)
    strap_px = np.vstack([p for p in [strip_median(out, newmask, st)[0], strip_median(out, newmask, sb)[0]] if p is not None]
                         or [np.zeros((0, 3), int)])
    strap = classify(strap_px) if len(strap_px) else dict(bucket='other', frac={}, hex='#CCCCCC')
    dial_px, _ = strip_median(out, newmask, dl)
    dial = classify(dial_px) if dial_px is not None else dict(bucket='other', frac={}, hex='#CCCCCC')
    case_px, _ = strip_median(out, newmask, cs)
    case = classify(case_px) if case_px is not None else dict(bucket='other', frac={}, hex='#CCCCCC')
    # 表壳最饱和的主色（用于软带款：色块取壳色）
    accent_hex = case['hex']
    accent_bucket = case['bucket']
    if case_px is not None and len(case_px):
        h, s, v = hsv_stats(case_px)
        sel = (s > 0.30) & (v > 0.25)
        if sel.mean() > 0.03:
            accent_hex = hexof(np.median(case_px[sel], axis=0))
            accent_bucket = classify(case_px[sel])['bucket']
    return dict(removed=removed, bbox=bbox, strap=strap, dial=dial, case=case,
                accent=accent_hex, accent_bucket=accent_bucket)


def refs():
    db = json.load(open('data/db.json'))
    s = set()
    for p in db['products']:
        for v in [p.get('image')] + [c.get('image') for c in (p.get('color_options') or [])] + list(p.get('gallery') or []):
            if v and v.startswith('/uploads/products/'):
                s.add(v.split('/uploads/products/')[1])
    return sorted(s)


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else '--analyze'
    names = refs()
    out = {}
    for i, n in enumerate(names, 1):
        fp = os.path.join(IMGDIR, n)
        if not os.path.exists(fp):
            continue
        res = analyze(fp)
        if not res:
            continue
        out[n] = res
        if mode == '--clean' and res['removed'] > 200:
            os.makedirs(BACKUP, exist_ok=True)
            if not os.path.exists(os.path.join(BACKUP, n)):
                shutil.copy2(fp, os.path.join(BACKUP, n))
            a, mask = load_mask(fp)
            lab, kmain, _ = main_bbox(mask)
            clean, _, _ = cleanup(a, mask, lab, kmain, main_bbox(mask)[2])
            Image.fromarray(clean.astype(np.uint8)).save(fp, quality=92, optimize=True)
        if i % 60 == 0:
            print(f'  {i}/{len(names)}', flush=True)
    json.dump(out, open('/tmp/color-analysis.json', 'w'), ensure_ascii=False, indent=1)
    print(f'完成 {len(out)} 张, 清理 {sum(1 for v in out.values() if v["removed"]>200)} 张 -> /tmp/color-analysis.json')
