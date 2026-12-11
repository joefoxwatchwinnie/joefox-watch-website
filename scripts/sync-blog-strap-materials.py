#!/usr/bin/env python3
"""创建「表带材质科普」博客（含中文校对稿）。图片随代码已 railway up，本脚本只写 db.json。"""
import argparse
import os
import re
import sys
import json

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER, PASS = 'admin', 'joefox2026'
SLUG = 'watch-strap-materials-steel-silicone-pu-nylon-buyers-guide'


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

    c = json.loads(os.popen("node -e \"process.stdout.write(JSON.stringify(require('%s/scripts/blog-strap-materials.content.js')))\"" % ROOT).read())

    s = requests.Session()
    s.headers['User-Agent'] = 'joefox-blog-sync/2.0'
    r = s.post(base + '/admin/login', data={'username': USER, 'password': PASS}, timeout=60)
    if r.status_code >= 400:
        sys.exit('login failed %s' % r.status_code)
    print('登录 OK', flush=True)

    ids = get_ids(s, base)
    data = {
        'title': c['title'],
        'slug': SLUG,
        'excerpt': c['excerpt'],
        'content': c['content'],
        'content_zh': c['content_zh'],
        'author': 'JOEFOX Team',
        'active': 'on',
        'category': c['category'],
        'image': '/assets/blog/blog-cover-strap-materials.jpg',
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
    checks = ['art-lede', 'art-tldr', 'art-quote', 'art-ratings', 'art-meter',
              'art-steps', 'art-claims', 'art-close', 'art-note',
              'Five Points to Write Into the Strap Spec', 'Say this',
              'Silicone', 'Nylon', 'PU / Resin', 'Steel']
    for ck in checks:
        print(('  OK  ' if ck in page.text else '  MISS'), ck, flush=True)
    print('  ZH leaked:', ('先记住三点' in page.text) or ('表带是顾客每天都要碰' in page.text), flush=True)
    for u in ['blog-cover-strap-materials', 'blog-strap-steel', 'blog-strap-silicone']:
        q = s.get(base + '/assets/blog/%s.jpg' % u, timeout=60)
        print('  IMG', q.status_code, len(q.content), u, flush=True)
    print('完成', flush=True)


if __name__ == '__main__':
    main()
