# -*- coding: utf-8 -*-
"""Round10: 上传 560 张 PDF 色卡图 + about 适配图，推送 74 款产品数据 + 3 篇博客文章。"""
import json, os, time, glob
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

B = 'https://www.joefoxwatch.com'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

s = requests.Session()
r = s.post(B + '/admin/login', data={'username': 'admin', 'password': 'joefox2026'}, timeout=30)
print('登录:', r.status_code, flush=True)

# ---------- 1. 上传产品色卡图 ----------
files = sorted(glob.glob('/tmp/pdf-colors/*-t*.jpg'))
files = [f for f in files if not f.endswith(('report.json',))]
files = [f for f in files if '-t' in os.path.basename(f)]
print(f'待上传图片 {len(files)} 张', flush=True)

def up(path, relpath):
    name = os.path.basename(path)
    for attempt in range(4):
        try:
            with open(path, 'rb') as f:
                r = s.post(B + '/admin/upload-image', files={'file': (name, f, 'image/jpeg')},
                           data={'relpath': relpath + name}, timeout=120)
            if r.status_code == 200:
                return name, 200
        except Exception:
            r = None
        time.sleep(1.5 * (attempt + 1))
    return name, getattr(r, 'status_code', 0) if r else 0

ok, fail = 0, []
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = [ex.submit(up, p, 'products/') for p in files]
    for i, fut in enumerate(as_completed(futs), 1):
        name, code = fut.result()
        if code == 200: ok += 1
        else: fail.append((name, code))
        if i % 50 == 0: print(f'  图片进度 {i}/{len(files)} 成功{ok}', flush=True)
print(f'图片上传: 成功 {ok}/{len(files)}, 失败 {len(fail)}', flush=True)
for name, code in fail[:10]: print('FAIL', name, code)

# ---------- 2. 上传 about 适配图 ----------
r = s.post(B + '/admin/upload-image', files={'file': ('about-adapted.jpg', open('data/uploads/about-adapted.jpg','rb'), 'image/jpeg')},
           data={'relpath': 'about-adapted.jpg'}, timeout=120)
print('about 图上传:', r.status_code, flush=True)

# ---------- 3. 设置首页 About 图 ----------
r = s.post(B + '/admin/factory', files={'image': ('about-adapted.jpg', open('data/uploads/about-adapted.jpg','rb'), 'image/jpeg')},
           data={}, timeout=60)
print('factory about 设置:', r.status_code, flush=True)

# ---------- 4. 推送 74 款产品 ----------
db = json.load(open('data/db.json'))
prods = {p['id'][3:].upper(): p for p in db['products'] if p['id'].startswith('dm-')}
ok, fail = 0, []
for pid, p in sorted(prods.items()):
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
    for attempt in range(3):
        try:
            r = s.post(B + '/admin/products/dm-' + pid, data=fields, timeout=90)
            if r.status_code == 200:
                ok += 1; break
            fail.append((pid, r.status_code))
        except Exception as e:
            fail.append((pid, str(e)[:40]))
        time.sleep(2)
    else:
        continue
    if ok % 20 == 0: print(f'  产品进度 {ok}/74', flush=True)
print(f'产品同步: 成功 {ok}/74, 失败 {len(set(f[0] for f in fail))}', flush=True)

# ---------- 5. 推送 3 篇博客 ----------
posts = db.get('posts', [])
pok = 0
for post in posts:
    r = s.post(B + '/admin/blog/add', data={
        'title': post['title'], 'slug': post['slug'], 'excerpt': post.get('excerpt',''),
        'content': post.get('content',''), 'author': post.get('author','JOEFOX Team')
    }, timeout=60)
    if r.status_code in (200, 302): pok += 1
    else: print('post fail', post['slug'], r.status_code)
print(f'博客推送: {pok}/{len(posts)}', flush=True)
print('ALL DONE', flush=True)
