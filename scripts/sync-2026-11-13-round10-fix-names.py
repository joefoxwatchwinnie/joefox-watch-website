# -*- coding: utf-8 -*-
"""按本地 db 引用清单，把 public/uploads/products/ 下的色卡图以正确文件名重传生产。"""
import json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

B = 'https://www.joefoxwatch.com'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

s = requests.Session()
r = s.post(B + '/admin/login', data={'username': 'admin', 'password': 'joefox2026'}, timeout=30)
print('登录:', r.status_code, flush=True)

db = json.load(open('data/db.json'))
refs = set()
for p in db['products']:
    for v in [p.get('image')] + [co.get('image') for co in (p.get('color_options') or [])] + list(p.get('gallery') or []):
        if v and v.startswith('/uploads/products/'):
            refs.add(v.split('/uploads/products/')[1])
files = ['public/uploads/products/' + n for n in sorted(refs) if os.path.exists('public/uploads/products/' + n)]
print(f'待上传 {len(files)} 张（按 db 引用名）', flush=True)

def up(path):
    name = os.path.basename(path)
    for attempt in range(4):
        try:
            with open(path, 'rb') as f:
                r = s.post(B + '/admin/upload-image', files={'file': (name, f, 'image/jpeg')},
                           data={'relpath': 'products/' + name}, timeout=120)
            if r.status_code == 200:
                return name, 200
        except Exception:
            r = None
        time.sleep(1.5 * (attempt + 1))
    return name, getattr(r, 'status_code', 0) if r else 0

ok, fail = 0, []
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = [ex.submit(up, p) for p in files]
    for i, fut in enumerate(as_completed(futs), 1):
        name, code = fut.result()
        if code == 200: ok += 1
        else: fail.append((name, code))
        if i % 100 == 0: print(f'  进度 {i}/{len(files)} 成功{ok}', flush=True)
print(f'重传完成: 成功 {ok}/{len(files)}, 失败 {len(fail)}', flush=True)
for name, code in fail[:10]: print('FAIL', name, code)
print('ALL DONE', flush=True)
