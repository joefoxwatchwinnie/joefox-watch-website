#!/usr/bin/env python3
"""创建「How to Build a Wholesale Watch Collection」博客（老板 2026-12-16 定稿）。图片随代码 railway up。"""
import argparse
import os
import re
import sys
import json

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER, PASS = 'admin', 'joefox2026'
SLUG = 'build-wholesale-watch-collection'

TITLE = 'How to Build a Wholesale Watch Collection for Your Target Market'
EXCERPT = ('Learn how to build a wholesale watch collection for your market. Explore product '
           'categories, price levels, model selection, colors, MOQ and order planning.')
CATEGORY = 'Products & Pricing'
RELATED = 'watch-brand-cost-breakdown,oem-watch-moq-and-lead-time-explained'
COVER = '/assets/blog/blog-cover-wholesale-collection.jpg'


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

    c = json.loads(os.popen("node -e \"process.stdout.write(JSON.stringify(require('%s/scripts/blog-wholesale-collection.content.js')))\"" % ROOT).read())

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
    print('  %s %-38s %s' % (action, SLUG, r.status_code), flush=True)

    page = s.get(base + '/blog/' + SLUG, timeout=60)
    print('  校验 %s  %d bytes' % (page.status_code, len(page.text)), flush=True)
    if page.status_code != 200:
        sys.exit('详情页非 200')
    checks = ['art-lede', 'art-quote', 'art-tbl', 'art-note', 'art-close',
              '60/30/10', 'Good&ndash;Better&ndash;Best', 'Landed Cost',
              'build-wholesale-watch-collection',
              'watch-brand-cost-breakdown', 'watch-dubai-reexport',
              'blog-collection-colorways.jpg', 'blog-collection-straps.jpg', 'blog-collection-display.jpg',
              'Products & Pricing', 'Planning your next wholesale watch collection?']
    for ck in checks:
        print(('  OK  ' if ck in page.text else '  MISS'), ck, flush=True)
    print('完成', flush=True)


if __name__ == '__main__':
    main()
