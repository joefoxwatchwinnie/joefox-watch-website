#!/usr/bin/env python3
"""把博客配图上传到站点的持久卷，并只更新文章的 image 字段。

用法：
  python3 scripts/sync-blog-images.py --base http://127.0.0.1:3000
  python3 scripts/sync-blog-images.py --base https://www.joefoxwatch.com

为什么不用 POST /admin/blog/:id：那个接口必须带全部字段，漏传 active 会把
文章下线，内容也会被本地副本覆盖。这里只调 /admin/upload-image 和
/admin/blog/:id/image 两个最小接口。
"""
import argparse
import mimetypes
import os
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER = 'admin'
PASS = 'joefox2026'

JOBS = [
    ('why-buy-wholesale-watches-from-joefox-factory', 'blog-factory-floor.jpg'),
    ('how-to-choose-a-watch-manufacturer', 'blog-qc-inspection.jpg'),
    ('analog-digital-dual-movement-watches-guide', 'blog-dual-movement.jpg'),
    ('oem-watch-moq-and-lead-time-explained', 'blog-plating.jpg'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='http://127.0.0.1:3000')
    args = ap.parse_args()
    base = args.base.rstrip('/')

    s = requests.Session()
    s.headers['User-Agent'] = 'joefox-blog-sync/1.0'

    r = s.post(base + '/admin/login', data={'username': USER, 'password': PASS},
               timeout=30, allow_redirects=True)
    if r.status_code != 200:
        print('login failed', r.status_code)
        return 1

    ok = 0
    idmap = resolve_ids(s, base)
    print('found posts:', len(idmap))

    for slug, fname in JOBS:
        local = os.path.join(ROOT, 'public', 'uploads', 'blog', fname)
        if not os.path.exists(local):
            print('MISSING file', local)
            continue
        rel = 'blog/' + fname
        ctype = mimetypes.guess_type(local)[0] or 'image/jpeg'
        with open(local, 'rb') as fh:
            up = s.post(base + '/admin/upload-image',
                        data={'relpath': rel},
                        files={'file': (fname, fh, ctype)},
                        timeout=120)
        if up.status_code != 200:
            print('UPLOAD FAIL', rel, up.status_code, up.text[:200])
            continue
        path = up.json().get('path')

        pid = idmap.get(slug)
        if not pid:
            print('POST NOT FOUND', slug)
            continue
        r2 = s.post(f'{base}/admin/blog/{pid}/image', json={'image': path}, timeout=30)
        if r2.status_code != 200:
            print('SET FAIL', slug, r2.status_code, r2.text[:200])
            continue
        print(f'OK  {slug:52s} -> {path}')
        ok += 1

    print(f'\n{ok}/{len(JOBS)} synced on {base}')
    return 0 if ok == len(JOBS) else 1


def resolve_ids(session, base):
    """从后台文章编辑页里取 id → slug 映射（/admin/blog/<id>）。"""
    import re
    r = session.get(base + '/admin/blog', timeout=30)
    if r.status_code != 200:
        return {}
    ids = re.findall(r'/admin/blog/([A-Za-z0-9\-_]+)', r.text)
    ids = [i for i in dict.fromkeys(ids) if i not in ('new', 'add')]
    out = {}
    for pid in ids:
        page = session.get(f'{base}/admin/blog/{pid}', timeout=30)
        m = re.search(r'name="slug"[^>]*value="([^"]*)"', page.text)
        if m:
            out[m.group(1)] = pid
    return out


if __name__ == '__main__':
    sys.exit(main())
