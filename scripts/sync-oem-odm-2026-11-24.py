# -*- coding: utf-8 -*-
"""同步 2026-11-24 的三项改动到线上。

  1. 上传 3 张新配图到持久卷（封面 + 两张三模式/资料清单图）
  2. 发布《Private Label, OEM or ODM》文章（OEM & Production 分类）
  3. 四款纯钢带石英 band_sur 0 -> 8，逐色 sur 同步（走 /admin/products/:id/pricing）

用法：
  python3 scripts/sync-oem-odm-2026-11-24.py
  python3 scripts/sync-oem-odm-2026-11-24.py --base http://127.0.0.1:3124
"""
import argparse
import json
import os
import re
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER, PASS = 'admin', 'joefox2026'
SLUG = 'private-label-oem-odm-watch-manufacturing'

# (本地路径, 持久卷内相对路径)
IMAGES = [
    ('public/uploads/blog/blog-cover-private-label.jpg', 'blog/blog-cover-private-label.jpg'),
    ('public/uploads/blog/blog-fig-three-models.jpg', 'blog/blog-fig-three-models.jpg'),
    ('public/uploads/blog/blog-fig-oem-inputs.jpg', 'blog/blog-fig-oem-inputs.jpg'),
]

# 款号 -> 目标加价（只看钢带颜色，银/灰仍为 0）
PRICING = {
    'qz-12087': 8,  # Lancer
    'qz-12094': 8,  # Fjordward
    'qz-12095': 8,  # Tideward
    'qz-12097': 8,  # Longshore
}
FREE_BUCKETS = {'silver', 'grey', 'gray'}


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

    manifest = json.load(open(os.path.join(ROOT, 'blog-content/manifest.json'), encoding='utf-8'))
    post = next(p for p in manifest['posts'] if p['slug'] == SLUG)

    s = requests.Session()
    s.headers['User-Agent'] = 'joefox-sync/2026-11-24'
    r = s.post(base + '/admin/login', data={'username': USER, 'password': PASS}, timeout=60)
    if r.status_code >= 400:
        sys.exit('login failed %s' % r.status_code)
    print('登录 OK', flush=True)

    # 1) 图片
    for local, rel in IMAGES:
        path = os.path.join(ROOT, local)
        with open(path, 'rb') as fh:
            r = s.post(base + '/admin/upload-image',
                       files={'file': (os.path.basename(local), fh, 'image/jpeg')},
                       data={'relpath': rel}, timeout=120)
        ok = r.ok and r.json().get('ok')
        print(('  img OK   ' if ok else '  img FAIL ') + rel, r.status_code,
              '' if ok else r.text[:120], flush=True)
        if not ok:
            sys.exit('图片上传失败，终止')

    # 2) 文章
    html = open(os.path.join(ROOT, 'blog-content', post['html']), encoding='utf-8').read().strip()
    data = {
        'title': post['title'],
        'slug': post['slug'],
        'excerpt': post['excerpt'],
        'content': html,
        'author': 'JOEFOX Team',
        'active': 'on',
        'category': post.get('category', ''),
        'pinned_sent': '1',
        'image': post['image'],
    }
    if post.get('pinned'):
        data['pinned'] = 'on'
    ids = get_ids(s, base)
    if SLUG in ids:
        r = s.post(base + '/admin/blog/' + ids[SLUG], data=data, allow_redirects=True, timeout=120)
        action = 'UPDATE'
    else:
        r = s.post(base + '/admin/blog/add', data=data, allow_redirects=True, timeout=120)
        action = 'NEW'
    print('  %s %-45s %s' % (action, SLUG, r.status_code), flush=True)
    pid = ids.get(SLUG) or get_ids(s, base).get(SLUG)
    if not pid:
        sys.exit('文章未出现在后台列表，终止')
    ri = s.post('%s/admin/blog/%s/image' % (base, pid), data={'image': post['image']}, timeout=60)
    print('    cover %-45s %s' % (post['image'], ri.status_code), flush=True)

    # 3) 四款石英调价
    ids_q = ','.join(PRICING.keys())
    cols = s.get('%s/api/colors?ids=%s' % (base, ids_q), timeout=60).json()
    for pid_prod, sur in PRICING.items():
        entry = cols.get(pid_prod) or {}
        labels = [c['label'] for c in entry.get('colors', []) if c.get('label')]
        payload = {
            'band_sur': sur,
            'color_sur': [{'label': lb, 'sur': sur} for lb in labels],
        }
        r = s.post('%s/admin/products/%s/pricing' % (base, pid_prod), json=payload, timeout=60)
        try:
            back = r.json()
        except Exception:
            back = {}
        ok = r.ok and back.get('ok')
        # 校验：除银灰外都应等于目标值
        got = [(c['label'], c['sur']) for c in back.get('color_options', [])]
        print('  %-9s %s band_sur=%s %s' % (
            pid_prod, 'OK ' if ok else 'FAIL', back.get('band_sur'), got), flush=True)
        if not ok:
            print('    ', r.status_code, r.text[:200], flush=True)

    # 4) 校验
    print('\n校验：', flush=True)
    page = s.get(base + '/blog/' + SLUG, timeout=60)
    print('  文章 %s %d bytes  RMB=%d  图=%d' % (
        page.status_code, len(page.text), page.text.count('RMB 1,500'),
        page.text.count('blog-fig-')), flush=True)
    for pid_prod in PRICING:
        pg = s.get('%s/product/%s' % (base, pid_prod), timeout=60)
        print('  产品 %-9s %s  +¥8 文案=%d  Incl.=%d' % (
            pid_prod, pg.status_code, pg.text.count('already include'), pg.text.count('Incl.')), flush=True)


if __name__ == '__main__':
    main()
