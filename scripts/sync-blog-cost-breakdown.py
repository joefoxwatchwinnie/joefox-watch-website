# -*- coding: utf-8 -*-
"""把「手表品牌成本拆解」博客同步到线上（封面 + 正文）。

做法：
  1. /admin/login
  2. 上传封面到持久卷（/admin/upload-image，relpath=blog/<name>.jpg）
  3. POST /admin/blog/add 发布（slug 已存在则 UPDATE）
  4. POST /admin/blog/<id>/image 设封面
  5. GET /blog/<slug> 校验

用法：
  python3 scripts/sync-blog-cost-breakdown.py                    # 同步到生产
  python3 scripts/sync-blog-cost-breakdown.py --base http://127.0.0.1:3124
"""
import argparse
import os
import re
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER, PASS = 'admin', 'joefox2026'

SLUG = 'watch-brand-cost-breakdown'
TITLE = 'How Much Does It Really Cost to Launch a Watch Brand? A Line-by-Line Breakdown'
EXCERPT = ('The real cost of a first watch order, line by line: sampling, tooling '
           '(free at 2,000+ pcs, RMB 300 below), unit price from ¥15, plating surcharges, '
           'packaging and freight — with a worked example you can copy into your own spreadsheet.')
CATEGORY = 'Products & Pricing'
COVER = '/uploads/blog/blog-cover-cost-breakdown.jpg'

IMAGES = [
    ('public/uploads/blog/blog-cover-cost-breakdown.jpg', 'blog/blog-cover-cost-breakdown.jpg'),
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

    html = open(os.path.join(ROOT, 'blog-content/watch-brand-cost-breakdown.html'), encoding='utf-8').read().strip()

    s = requests.Session()
    s.headers['User-Agent'] = 'joefox-blog-sync/2.0'
    r = s.post(base + '/admin/login', data={'username': USER, 'password': PASS}, timeout=60)
    if r.status_code >= 400:
        sys.exit('login failed %s' % r.status_code)
    print('登录 OK', flush=True)

    # 1) 封面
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
        'title': TITLE,
        'slug': SLUG,
        'excerpt': EXCERPT,
        'content': html,
        'author': 'JOEFOX Team',
        'active': 'on',
        'category': CATEGORY,
        'pinned_sent': '1',
        'image': COVER,
    }
    if SLUG in ids:
        r = s.post(base + '/admin/blog/' + ids[SLUG], data=data, allow_redirects=True, timeout=120)
        action = 'UPDATE'
    else:
        r = s.post(base + '/admin/blog/add', data=data, allow_redirects=True, timeout=120)
        action = 'NEW'
    print('  %s %-45s %s' % (action, SLUG, r.status_code), flush=True)

    pid = ids.get(SLUG) or get_ids(s, base).get(SLUG)
    ri = s.post('%s/admin/blog/%s/image' % (base, pid), data={'image': COVER}, timeout=60)
    print('    cover %-45s %s %s' % (COVER, ri.status_code, '' if ri.ok else ri.text[:100]), flush=True)

    # 3) 校验
    page = s.get(base + '/blog/' + SLUG, timeout=60)
    print('  校验 %s  %d bytes' % (page.status_code, len(page.text)), flush=True)
    if page.status_code != 200:
        sys.exit('详情页非 200')
    print('完成', flush=True)


if __name__ == '__main__':
    main()
