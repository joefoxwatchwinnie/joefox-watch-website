#!/usr/bin/env python3
"""创建「表壳与表盘材质工艺」博客（只发英文，老板确认的长文）。图片随代码 railway up。"""
import argparse
import os
import re
import sys
import json

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER, PASS = 'admin', 'joefox2026'
SLUG = 'watch-case-materials-and-finishes'

TITLE = 'Watch Case Materials: Stainless Steel, Alloy & PVD Guide'
EXCERPT = ('Understanding stainless steel, alloy cases, mineral glass, electroplating and PVD coatings — '
           'and how material selection affects watch quality, durability and wholesale pricing.')
CATEGORY = 'Materials & Craftsmanship'
RELATED = 'watch-brand-cost-breakdown,watch-strap-materials-steel-silicone-pu-nylon-buyers-guide'
COVER = '/assets/blog/blog-cover-case-materials-v2.jpg'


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

    c = json.loads(os.popen("node -e \"process.stdout.write(JSON.stringify(require('%s/scripts/blog-case-dial-materials.content.js')))\"" % ROOT).read())

    s = requests.Session()
    s.headers['User-Agent'] = 'joefox-blog-sync/2.0'
    r = s.post(base + '/admin/login', data={'username': USER, 'password': PASS}, timeout=60)
    if r.status_code >= 400:
        sys.exit('login failed %s' % r.status_code)
    print('登录 OK', flush=True)

    ids = get_ids(s, base)
    data = {
        'title': TITLE,
        'slug': SLUG,
        'excerpt': EXCERPT,
        'content': c['content'],
        'author': 'JOEFOX Team',
        'active': 'on',
        'category': CATEGORY,
        'related': RELATED,
        'image': COVER,
    }
    if SLUG in ids:
        r = s.post(base + '/admin/blog/' + ids[SLUG], data=data, allow_redirects=True, timeout=120)
        action = 'UPDATE'
    else:
        r = s.post(base + '/admin/blog/add', data=data, allow_redirects=True, timeout=120)
        action = 'NEW'
    print('  %s %-45s %s' % (action, SLUG, r.status_code), flush=True)

    page = s.get(base + '/blog/' + SLUG, timeout=60)
    print('  校验 %s  %d bytes' % (page.status_code, len(page.text)), flush=True)
    if page.status_code != 200:
        sys.exit('详情页非 200')
    checks = ['art-lede', 'art-tldr', 'art-quote', 'art-steps', 'art-close', 'art-tbl',
              'Zinc Alloy', 'Stainless Steel', 'Sapphire', 'Electroplating', 'PVD',
              'Physical Vapour Deposition', '316L', 'Sunray', 'Materials & Craftsmanship']
    for ck in checks:
        print(('  OK  ' if ck in page.text else '  MISS'), ck, flush=True)
    print('完成', flush=True)


if __name__ == '__main__':
    main()
