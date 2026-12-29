#!/usr/bin/env python3
"""发布「Mineral Glass vs Sapphire Crystal: Which Watch Crystal Is Right for Your Collection?」

事实口径：219 款现有型号全部矿物玻璃（74 双显 Mineral Glass / 145 石英 Mineral Crystal），
不提供蓝宝石现货；本文为采购科普与配置说明。图片随代码 railway up 部署到 /assets/blog/。
"""
import argparse
import json
import os
import re
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER, PASS = 'admin', 'joefox2026'
SLUG = 'mineral-glass-vs-sapphire-crystal'
TITLE = 'Mineral Glass vs Sapphire Crystal: Which Watch Crystal Is Right for Your Collection?'
EXCERPT = ('Compare mineral glass and sapphire crystal for watches. Explore scratch resistance, '
           'durability, clarity, impact performance and cost to pick the right crystal for your watch line.')
CATEGORY = 'Materials & Craftsmanship'
RELATED = 'watch-water-resistance-30m-50m-100m-buyers-guide,how-to-evaluate-a-watch-sample-before-bulk-order'
COVER = '/uploads/blog/blog-cover-crystal-guide-v2.jpg'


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

    c = json.loads(os.popen(
        "node -e \"process.stdout.write(JSON.stringify(require('%s/scripts/blog-crystal-guide.content.js')))\"" % ROOT
    ).read())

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
    print('  %s %-50s %s' % (action, SLUG, r.status_code), flush=True)

    page = s.get(base + '/blog/' + SLUG, timeout=60)
    print('  校验 %s  %d bytes' % (page.status_code, len(page.text)), flush=True)
    if page.status_code != 200:
        sys.exit('详情页非 200')
    checks = ['art-lede', 'art-note', 'art-faq', '219 references',
              'Mineral Glass', 'Mineral Crystal', 'Sapphire crystal is not a stock option',
              '1. What Is Mineral Glass?', '2. What Is Sapphire Crystal?',
              '3. Side-by-Side Comparison', '4. Matching Crystal to Your Watch Line',
              '5. Five Points to Confirm Before Ordering', '6. Why the Full Watch Specification Matters',
              'blog-cover-crystal-guide-v2.jpg', 'blog-crystal-mineral-range-v2.jpg',
              'blog-crystal-assembly-v2.jpg', 'blog-crystal-seal-test-v2.jpg', 'blog-crystal-inspection-v2.jpg',
              'Explore Watch Collections', 'Discuss an OEM/ODM Project',
              '/oem-odm-service', '/products', 'Materials &amp; Craftsmanship']
    miss = []
    for ck in checks:
        ok = ck in page.text
        print(('  OK  ' if ok else '  MISS'), ck, flush=True)
        if not ok:
            miss.append(ck)
    if miss:
        sys.exit('MISS: ' + ', '.join(miss))
    print('完成', flush=True)


if __name__ == '__main__':
    main()
