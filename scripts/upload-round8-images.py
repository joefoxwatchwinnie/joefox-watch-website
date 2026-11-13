# -*- coding: utf-8 -*-
"""上传 2026-11-13 round8 变更图片到生产持久卷：87 张重排单表图 + 1523B 三张新色图"""
import json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

B = 'https://joefox-b2b-production.up.railway.app'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

files = [f'scripts/.backup-refill/{n}' for n in os.listdir('scripts/.backup-refill')]
files += ['public/uploads/products/1523B-c10.jpg', 'public/uploads/products/1523B-c11.jpg',
          'public/uploads/products/1523B-c12.jpg']
print(f'待上传 {len(files)} 个文件', flush=True)

s = requests.Session()
r = s.post(B + '/admin/login', data={'username': 'admin', 'password': 'joefox2026'}, timeout=30)
print('登录:', r.status_code, flush=True)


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
        if code == 200:
            ok += 1
        else:
            fail.append((name, code))
        if i % 30 == 0:
            print(f'进度 {i}/{len(files)} 成功{ok}', flush=True)

print(f'完成: 成功 {ok}/{len(files)}, 失败 {len(fail)}')
for name, code in fail[:20]:
    print('FAIL', name, code)
