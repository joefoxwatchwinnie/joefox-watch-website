#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""颜色审计：对每个 color_option 图片做表带颜色分类，与数据库名字比对。
输出 /tmp/color-audit/report.json + 蒙太奇 /tmp/color-audit/ 供人工核验。
不修改任何数据。"""
import json, os, math
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

# 人工已核验过的款式：跳过重命名（彩色塑料学生表 + 用户刚指定的新色）
SKIP_PRODUCTS = {'dm-24007', 'dm-2420', 'dm-1523B'}


def classify(img_path):
    """返回 (类别, 置信度dict)。类别: silver/black/blue/gold/rose/tw_gold/tw_rose/exotic"""
    im = Image.open(img_path).convert('RGB')
    im.thumbnail((260, 340))
    a = np.asarray(im).astype(np.float32) / 255.0
    h, w = a.shape[:2]
    mx = a.max(-1); mn = a.min(-1)
    v = mx
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    d = np.maximum(mx - mn, 1e-6)
    hue = np.zeros_like(mx)
    m_ = mx == a[..., 0]; hue[m_] = ((a[..., 1] - a[..., 2])[m_] / d[m_]) % 6
    m_ = mx == a[..., 1]; hue[m_] = ((a[..., 2] - a[..., 0])[m_] / d[m_]) + 2
    m_ = mx == a[..., 2]; hue[m_] = ((a[..., 0] - a[..., 1])[m_] / d[m_]) + 4
    hue *= 60
    nonwhite = (v < 0.93) | (s > 0.13)
    if nonwhite.sum() < 60:
        return 'empty', {}
    ys, xs = np.where(nonwhite)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    # 表带区：内容 bbox 的上 22% + 下 28% + 中段左右各 12%
    yy, xx = np.mgrid[0:h, 0:w]
    band = (((yy - y0) < 0.22 * bh) | ((yy - y0) > 0.72 * bh) |
            (((xx - x0) < 0.12 * bw) | ((xx - x0) > 0.88 * bw)) &
            ((yy - y0 > 0.22 * bh) & ((yy - y0) < 0.72 * bh)))
    mask = band & nonwhite
    if mask.sum() < 50:
        mask = nonwhite
    hh, ss, vv, hu = hue[mask], s[mask], v[mask], hue[mask]
    gold = ((hu >= 28) & (hu <= 62) & (ss > 0.30) & (vv > 0.25)).mean()
    rose = (((hu >= 332) | (hu <= 20)) & (ss > 0.22) & (ss < 0.68) & (vv > 0.42)).mean()
    blue = ((hu >= 185) & (hu <= 262) & (ss > 0.28)).mean()
    black = (vv < 0.28).mean()
    silver = ((ss < 0.18) & (vv > 0.42)).mean()
    med_v = float(np.median(vv))
    conf = dict(gold=round(float(gold), 2), rose=round(float(rose), 2), blue=round(float(blue), 2),
                black=round(float(black), 2), silver=round(float(silver), 2), med_v=round(med_v, 2))
    # 类别判定
    if gold > 0.18 and silver > 0.25:
        return 'tw_gold', conf
    if rose > 0.15 and silver > 0.25:
        return 'tw_rose', conf
    if blue > 0.28:
        return 'blue', conf
    if gold > 0.32:
        return 'gold', conf
    if rose > 0.28:
        return 'rose', conf
    if black > 0.45 or med_v < 0.40:
        if blue > 0.30:
            return 'blue', conf
        return 'black', conf
    if silver > 0.35:
        return 'silver', conf
    # 异常色（绿/红/橙/粉/紫/棕/白带）
    sat = ss > 0.30
    if sat.mean() > 0.25:
        return 'exotic', conf
    if med_v > 0.85:
        return 'white', conf
    return 'unknown', conf


NAME2CLS = {
    'silver': 'silver', 'black': 'black', 'blue': 'blue', 'gold': 'gold',
    'rose gold': 'rose', 'two-tone gold': 'tw_gold', 'two-tone rose gold': 'tw_rose',
    'white': 'white', 'grey': 'gray', 'gray': 'gray', 'green': 'green', 'pink': 'pink',
    'orange': 'orange', 'brown': 'brown', 'beige': 'beige', 'other': 'other',
}
CLS2NAME = {
    'silver': 'Silver', 'black': 'Black', 'blue': 'Blue', 'gold': 'Gold',
    'rose': 'Rose Gold', 'tw_gold': 'Two-Tone Gold', 'tw_rose': 'Two-Tone Rose Gold',
    'white': 'White', 'gray': 'Grey', 'green': 'Green', 'pink': 'Pink',
    'orange': 'Orange', 'brown': 'Brown', 'beige': 'Beige',
}


def main():
    db = json.load(open('data/db.json', encoding='utf-8'))
    os.makedirs('/tmp/color-audit', exist_ok=True)
    results = []   # (pid, idx, name, cls, conf, img)
    for p in db['products']:
        if p['id'] in SKIP_PRODUCTS:
            continue
        for i, c in enumerate(p.get('color_options') or []):
            path = 'public' + c['image']
            if not os.path.exists(path):
                results.append((p['id'], i, c['name'], 'missing', {}, c['image']))
                continue
            cls, conf = classify(path)
            norm = NAME2CLS.get((c['name'] or '').strip().lower(), 'other')
            if norm == 'other':
                # 未知名：保留，标 flag
                results.append((p['id'], i, c['name'], cls, conf, c['image']))
                continue
            if norm == cls or (norm == 'gray' and cls == 'silver'):
                continue
            results.append((p['id'], i, c['name'], cls, conf, c['image']))
    print(f'不一致/待核验: {len(results)}')
    json.dump(results, open('/tmp/color-audit/report.json', 'w'), ensure_ascii=False)
    # 按产品分组的蒙太奇（每行一个产品）
    byp = {}
    for r in results:
        byp.setdefault(r[0], []).append(r)
    keys = sorted(byp)
    cols, cw, ch = 8, 190, 250
    per = 40
    for pg in range(math.ceil(len(keys) / per)):
        sheet = Image.new('RGB', (cols * cw, per * ch), 'white')
        dr = ImageDraw.Draw(sheet)
        for ri, pid in enumerate(keys[pg * per:(pg + 1) * per]):
            for ci, (p_, idx, name, cls, conf, img) in enumerate(byp[pid][:6]):
                try:
                    t = Image.open('public' + img)
                    t.thumbnail((cw - 30, ch - 60))
                except Exception:
                    continue
                x, y = ci * cw + 5, ri * ch + 5
                sheet.paste(t, (x, y))
                dr.rectangle([x, y + ch - 48, x + cw - 12, y + ch - 12], fill='white', outline='red')
                dr.text((x + 2, y + ch - 46), f'{name[:12]}', fill='red')
                dr.text((x + 2, y + ch - 34), f'-> {cls}', fill='blue')
                dr.text((x + 2, y + ch - 22), f'g{conf.get("gold",0)} s{conf.get("silver",0)}', fill='black')
                dr.text((x + 2, y + ch - 10), pid.replace('dm-', '').replace('qz-', ''), fill='black')
        sheet.save(f'/tmp/color-audit/montage-{pg+1}.jpg', quality=85)
        print(f'montage-{pg+1}.jpg ({len(keys[pg*per:(pg+1)*per])} 款)')
    # 统计按类别
    from collections import Counter
    cc = Counter(r[3] for r in results)
    print('判定分布:', dict(cc))


if __name__ == '__main__':
    main()
