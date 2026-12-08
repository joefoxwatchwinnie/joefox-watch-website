# -*- coding: utf-8 -*-
"""把「表盘制造」博客同步到线上（图片 + 正文）。

做法：
  1. /admin/login
  2. 上传 3 张配图到持久卷（/admin/upload-image，relpath=blog/<name>.jpg）
  3. 新 slug 走 POST /admin/blog/add
  4. 单独 POST /admin/blog/<id>/image 设封面
  5. GET /blog/<slug> 校验

用法：
  python3 scripts/sync-blog-dial.py                 # 同步到生产
  python3 scripts/sync-blog-dial.py --base http://127.0.0.1:3011
"""
import argparse
import os
import re
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER, PASS = 'admin', 'joefox2026'

SLUG = 'how-a-watch-dial-is-made-from-drawing-to-production'

IMAGES = [
    ('public/uploads/blog/blog-cover-dial-manufacturing.jpg', 'blog/blog-cover-dial-manufacturing.jpg'),
    ('public/uploads/blog/blog-fig-dial-sunray.jpg', 'blog/blog-fig-dial-sunray.jpg'),
    ('public/uploads/blog/blog-fig-dial-applied-index.jpg', 'blog/blog-fig-dial-applied-index.jpg'),
]


def get_ids(s, base):
    r = s.get(base + '/admin/blog', timeout=60)
    r.raise_for_status()
    out = {}
    for row in re.split(r'<tr>', r.text):
        m = re.search(r'<code>([a-z0-9\-]+)</code>', row)
        i = re.search(r'/admin/blog/([^"/]+)"\s+class="btn"', row)
        if m and i:
            out[m.group(1)] = i.group(1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://www.joefoxwatch.com')
    args = ap.parse_args()
    base = args.base.rstrip('/')

    title = 'How a Watch Dial Is Made: From Drawing to a Finished Piece'
    excerpt = ('A dial is built in six layers, not printed as one picture. How texture, colour, '
               'printing, lume and coating are controlled — and the spec lines that keep a batch from drifting.')
    category = 'Inside the Factory'
    cover = '/uploads/blog/blog-cover-dial-manufacturing.jpg'

    html = open(os.path.join(ROOT, 'blog-content/dial-manufacturing.html'), encoding='utf-8').read().strip()

    s = requests.Session()
    s.headers['User-Agent'] = 'joefox-blog-sync/2.0'
    r = s.post(base + '/admin/login', data={'username': USER, 'password': PASS}, timeout=60)
    if r.status_code >= 400:
        sys.exit('login failed %s' % r.status_code)
    print('登录 OK', flush=True)

    # 1) 图片
    for local, rel in IMAGES:
        path = os.path.join(ROOT, local)
        name = os.path.basename(local)
        with open(path, 'rb') as fh:
            r = s.post(base + '/admin/upload-image',
                       files={'file': (name, fh, 'image/jpeg')},
                       data={'relpath': rel}, timeout=120)
        ok = r.ok and r.json().get('ok')
        print(('  img OK  ' if ok else '  img FAIL') + rel, r.status_code,
              r.text[:120] if not ok else '', flush=True)
        if not ok:
            sys.exit('图片上传失败，终止')

    # 2) 正文
    ids = get_ids(s, base)
    data = {
        'title': title,
        'slug': SLUG,
        'excerpt': excerpt,
        'content': html,
        'author': 'JOEFOX Team',
        'active': 'on',
        'category': category,
        'pinned_sent': '1',
        'image': cover,
    }
    if SLUG in ids:
        r = s.post(base + '/admin/blog/' + ids[SLUG], data=data, allow_redirects=True, timeout=120)
        action = 'UPDATE'
    else:
        r = s.post(base + '/admin/blog/add', data=data, allow_redirects=True, timeout=120)
        action = 'NEW'
    print('  %s %-45s %s' % (action, SLUG, r.status_code), flush=True)

    pid = ids.get(SLUG) or get_ids(s, base).get(SLUG)
    ri = s.post('%s/admin/blog/%s/image' % (base, pid), data={'image': cover}, timeout=60)
    print('    cover %-45s %s %s' % (cover, ri.status_code, '' if ri.ok else ri.text[:100]), flush=True)

    # 3) 校验
    page = s.get(base + '/blog/' + SLUG, timeout=60)
    print('  校验 %s  %d bytes' % (page.status_code, len(page.text)), flush=True)
    if page.status_code != 200:
        sys.exit('详情页非 200')
    print('完成', flush=True)


if __name__ == '__main__':
    main()
