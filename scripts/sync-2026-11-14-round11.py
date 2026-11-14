# -*- coding: utf-8 -*-
"""Round11: 上传清理后的产品色卡图 + 推送 219 款产品的颜色/表带/加价模型 + 4 篇博客文章。"""
import json, os, re, time, glob, subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

B = 'https://www.joefoxwatch.com'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

s = requests.Session()
r = s.post(B + '/admin/login', data={'username': 'admin', 'password': 'joefox2026'}, timeout=40)
print('登录:', r.status_code, flush=True)
assert r.status_code in (200, 302)

# ---------- 1. 待上传图片（最近一次提交里被清理过的色卡图） ----------
out = subprocess.run(['git', 'diff', '--name-only', 'HEAD~1', 'HEAD', '--', 'public/uploads/products'],
                     capture_output=True, text=True).stdout
files = [l.strip() for l in out.splitlines() if l.strip().lower().endswith(('.jpg', '.jpeg', '.png'))]
if not files:  # 兜底：上传所有色卡图
    files = sorted(glob.glob('public/uploads/products/*-c*.jpg'))
print(f'待上传图片 {len(files)} 张', flush=True)


def up(path):
    name = os.path.basename(path)
    for attempt in range(4):
        try:
            with open(path, 'rb') as f:
                r = s.post(B + '/admin/upload-image',
                           files={'file': (name, f, 'image/jpeg')},
                           data={'relpath': 'products/' + name}, timeout=120)
            if r.status_code == 200:
                return name, 200
        except Exception:
            pass
        time.sleep(1.5 * (attempt + 1))
    return name, 0


ok, fail = 0, []
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = [ex.submit(up, p) for p in files]
    for i, fut in enumerate(as_completed(futs), 1):
        name, code = fut.result()
        if code == 200:
            ok += 1
        else:
            fail.append(name)
        if i % 50 == 0:
            print(f'  图片进度 {i}/{len(files)} 成功{ok}', flush=True)
print(f'图片上传: 成功 {ok}/{len(files)}, 失败 {len(fail)}', flush=True)
for n in fail[:10]:
    print('  FAIL', n, flush=True)

# ---------- 2. 推送 219 款产品（含颜色模型） ----------
db = json.load(open('data/db.json', encoding='utf-8'))
prods = db['products']
print(f'产品 {len(prods)} 款', flush=True)

pok, pfail = 0, []
for p in prods:
    sp = p.get('specs') or {}
    fields = {
        'title': p.get('title', ''), 'name': p.get('name', ''), 'model': p.get('model', ''),
        'series': p.get('series', 'dual-movement'), 'category': p.get('category', ''),
        'movement': p.get('movement', ''), 'japanese_option': p.get('japanese_option', '') or '',
        'gold_option': p.get('gold_option', '') or '',
        'moq_mono': p.get('moq_mono', '') or '', 'moq_mixed': p.get('moq_mixed', '') or '',
        'colors': str(p.get('colors', 0)),
        'description': p.get('description', ''),
        'features': '\n'.join(p.get('features') or []),
        'gallery': '\n'.join(p.get('gallery') or []),
        'sort_order': str(p.get('sort_order', 999)),
        'active': 'on',
        'image': p.get('image', ''),
        'band_type': p.get('band_type', 'steel'),
        'band_note': p.get('band_note', ''),
        'spec_thickness': sp.get('case_thickness', ''), 'spec_diameter': sp.get('case_diameter', ''),
        'spec_band': sp.get('band_width', ''), 'spec_weight': sp.get('weight', ''),
        'spec_crystal': sp.get('crystal', 'Mineral Glass'), 'spec_case': sp.get('case', ''),
        'spec_strap': sp.get('strap', ''),
        'color_options_json': json.dumps(p.get('color_options', []), ensure_ascii=False),
    }
    for j, t in enumerate((p.get('tiers') or [])[:4]):
        fields[f'tier_qty_{j}'] = str(t.get('qty', ''))
        fields[f'tier_price_{j}'] = str(t.get('price', ''))
    for attempt in range(3):
        try:
            r = s.post(B + '/admin/products/' + p['id'], data=fields, timeout=90)
            if r.status_code == 200:
                pok += 1
                break
            pfail.append((p['id'], r.status_code))
        except Exception as e:
            pfail.append((p['id'], str(e)[:40]))
        time.sleep(2)
    if pok % 30 == 0 and pok:
        print(f'  产品进度 {pok}/{len(prods)}', flush=True)
print(f'产品同步: 成功 {pok}/{len(prods)}, 失败 {len(set(f[0] for f in pfail))}', flush=True)
for f in pfail[:10]:
    print('  FAIL', f, flush=True)

# ---------- 3. 推送博客（同 slug 走更新，否则新增） ----------
html = s.get(B + '/admin/blog', timeout=40).text
slug2id = {}
for m in re.finditer(r'/admin/blog/([\w-]+)"[^>]*>(?:<[^>]+>)*Edit', html):
    pass
rows = re.findall(r'<a href="/admin/blog/([\w-]+)"', html)
# 从编辑页取 slug 更稳
for pid in dict.fromkeys(rows):
    try:
        page = s.get(B + '/admin/blog/' + pid, timeout=30).text
        m = re.search(r'name="slug"[^>]*value="([^"]*)"', page)
        if m:
            slug2id[m.group(1).strip()] = pid
    except Exception:
        pass
print('线上已有文章:', list(slug2id.items()), flush=True)

bpok = 0
for post in db.get('posts', []):
    if not post.get('active'):
        continue
    data = {
        'title': post['title'], 'slug': post['slug'], 'excerpt': post.get('excerpt', ''),
        'content': post.get('content', ''), 'author': post.get('author', 'JOEFOX Team'),
        'image': post.get('image', ''), 'active': 'on',
    }
    pid = slug2id.get(post['slug'])
    url = B + ('/admin/blog/' + pid if pid else '/admin/blog/add')
    r = s.post(url, data=data, timeout=90)
    if r.status_code in (200, 302):
        bpok += 1
        print('  ok', post['slug'], '->', 'update' if pid else 'new', flush=True)
    else:
        print('  FAIL', post['slug'], r.status_code, flush=True)
print(f'博客同步: {bpok}/{len([p for p in db.get("posts", []) if p.get("active")])}', flush=True)
print('ALL DONE', flush=True)
