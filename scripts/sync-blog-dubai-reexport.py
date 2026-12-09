# -*- coding: utf-8 -*-
"""把「迪拜转口分销指南」博客同步到线上（封面 + 正文 + 配图）。

用法：
  python3 scripts/sync-blog-dubai-reexport.py
"""
import argparse
import os
import re
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER, PASS = 'admin', 'joefox2026'

SLUG = 'watch-dubai-reexport'
TITLE = 'Dubai Watch Wholesale: Sourcing, Local Stock, JAFZA Re-Export and Middle East Distribution'
EXCERPT = ('How Dubai watch wholesale works: where to buy in Deira, local stock vs. factory-direct supply '
           'from China, JAFZA re-export procedures, and how to plan supply for Saudi Arabia and the GCC — '
           'with a physical JOEFOX showroom in Dubai.')
CATEGORY = 'Sourcing & Distribution'
COVER = '/uploads/blog/blog-dubai-storefront.jpg'

IMAGES = [
    ('public/uploads/blog/blog-dubai-storefront.jpg', 'blog/blog-dubai-storefront.jpg'),
    ('public/uploads/blog/blog-dubai-showroom.jpg', 'blog/blog-dubai-showroom.jpg'),
    ('public/uploads/blog/blog-dubai-stock.jpg', 'blog/blog-dubai-stock.jpg'),
    ('public/uploads/blog/blog-dubai-route.jpg', 'blog/blog-dubai-route.jpg'),
    ('public/uploads/blog/blog-dubai-inspect.jpg', 'blog/blog-dubai-inspect.jpg'),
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

    html = open(os.path.join(ROOT, 'blog-content/watch-dubai-reexport.html'), encoding='utf-8').read().strip()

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
