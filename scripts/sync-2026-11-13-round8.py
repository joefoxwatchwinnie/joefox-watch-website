#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round8: 1523B 新增 Beige/Green/Black 三色（价格不变 sur=0），黑色当主图。
1) 三张白底图标准化为 1200x1600 白底画布 -> products/1523B-c10/11/12.jpg
2) 更新本地 db.json（color_options 追加、image=c12、gallery 追加 c10/c11、colors=12）
3) --push 时同步生产（POST /admin/products/dm-1523B 全字段）
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

SRC = '/Users/cc/Desktop/cc/跨境运营/产品图片汇总/2mb/1523b/'
MAP = [('米色白底图.png', '1523B-c10.jpg', 'Beige'),
       ('绿色-白底图.png', '1523B-c11.jpg', 'Green'),
       ('黑色白底图.png', '1523B-c12.jpg', 'Black')]
TW, TH, FILL = 1200, 1600, 0.86


def normalize(src, dst):
    im = Image.open(src).convert('RGB')
    a = np.asarray(im.convert('L'))
    ys, xs = np.where(a < 245)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    pw, ph = int((x1 - x0) * 0.02), int((y1 - y0) * 0.02)
    cell = im.crop((max(0, x0 - pw), max(0, y0 - ph), min(im.width, x1 + pw), min(im.height, y1 + ph)))
    scale = (TH * FILL) / cell.height
    scale = min(scale, (TW * 0.94) / cell.width)
    nw, nh = round(cell.width * scale), round(cell.height * scale)
    big = cell.resize((nw, nh), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2.2, 120, 2))
    canvas = Image.new('RGB', (TW, TH), 'white')
    canvas.paste(big, ((TW - nw) // 2, (TH - nh) // 2))
    canvas.save(dst, quality=90)
    print('生成', dst)


def update_db():
    db = json.load(open('data/db.json', encoding='utf-8'))
    p = next(x for x in db['products'] if x['id'] == 'dm-1523B')
    have = {c['image'] for c in p.get('color_options', [])}
    for _, fname, cname in MAP:
        rel = '/uploads/products/' + fname
        if rel not in have:
            p['color_options'].append({'name': cname, 'image': rel, 'sur': 0})
    p['image'] = '/uploads/products/1523B-c12.jpg'
    gal = [g for g in (p.get('gallery') or []) if '/c12' not in g]
    for _, fname, _ in MAP[:2]:
        rel = '/uploads/products/' + fname
        if rel not in gal:
            gal.append(rel)
    p['gallery'] = gal
    p['colors'] = len(p['color_options'])
    json.dump(db, open('data/db.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('db.json 已更新: colors=%s image=%s gallery=%d' % (p['colors'], p['image'], len(gal)))


def push():
    B = 'https://www.joefoxwatch.com'
    s = requests.Session()
    r = s.post(B + '/admin/login', data={'username': 'admin', 'password': 'joefox2026'}, timeout=30)
    print('登录:', r.status_code)
    db = json.load(open('data/db.json', encoding='utf-8'))
    p = next(x for x in db['products'] if x['id'] == 'dm-1523B')
    sp = p.get('specs') or {}
    fields = {
        'title': p.get('title', ''), 'name': p.get('name', ''), 'model': p.get('model', ''),
        'series': p.get('series', 'dual-movement'), 'category': p.get('category', ''),
        'movement': p.get('movement', ''), 'japanese_option': p.get('japanese_option', ''),
        'gold_option': p.get('gold_option', '') or '', 'moq_mono': p.get('moq_mono', ''),
        'moq_mixed': p.get('moq_mixed', ''), 'colors': str(p.get('colors', 0)),
        'description': p.get('description', ''), 'features': '\n'.join(p.get('features') or []),
        'gallery': '\n'.join(p.get('gallery') or []), 'sort_order': str(p.get('sort_order', 999)),
        'active': 'on', 'image': p.get('image', ''),
        'spec_thickness': sp.get('case_thickness', ''), 'spec_diameter': sp.get('case_diameter', ''),
        'spec_band': sp.get('band_width', ''), 'spec_weight': sp.get('weight', ''),
        'spec_crystal': sp.get('crystal', 'Mineral Glass'), 'spec_case': sp.get('case', ''),
        'spec_strap': sp.get('strap', ''),
        'color_options': json.dumps(p.get('color_options', []), ensure_ascii=False),
    }
    for j, t in enumerate((p.get('tiers') or [])[:4]):
        fields[f'tier_qty_{j}'] = str(t.get('qty', ''))
        fields[f'tier_price_{j}'] = str(t.get('price', ''))
    r = s.post(B + '/admin/products/dm-1523B', data=fields, timeout=60)
    print('同步 dm-1523B:', r.status_code)


if __name__ == '__main__':
    for src, dst, _ in MAP:
        out = 'public/uploads/products/' + dst
        if not os.path.exists(out):
            normalize(SRC + src, out)
        else:
            print('已存在', out)
    update_db()
    if '--push' in sys.argv:
        push()
