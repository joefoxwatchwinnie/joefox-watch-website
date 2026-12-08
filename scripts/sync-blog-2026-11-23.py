# -*- coding: utf-8 -*-
"""把 blog-content/ 的 5 篇英文博客同步到线上（图片 + 正文）。

做法：
  1. /admin/login
  2. 上传 5 张配图到持久卷（/admin/upload-image，relpath=blog/<name>.jpg）
  3. 已存在的 slug 走 POST /admin/blog/<id>（带全字段，active=on）
     新 slug 走 POST /admin/blog/add
  4. 逐篇 GET /blog/<slug> 校验

用法：
  python3 scripts/sync-blog-2026-11-23.py                # 同步到生产
  python3 scripts/sync-blog-2026-11-23.py --base http://127.0.0.1:3011
"""
import argparse
import json
import os
import re
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER, PASS = 'admin', 'joefox2026'

# (本地路径, 持久卷内的相对路径)
IMAGES = [
    # 5 张封面
    ('public/uploads/blog/blog-cover-process.jpg', 'blog/blog-cover-process.jpg'),
    ('public/uploads/blog/blog-cover-factory.jpg', 'blog/blog-cover-factory.jpg'),
    ('public/uploads/blog/blog-cover-audit.jpg', 'blog/blog-cover-audit.jpg'),
    ('public/uploads/blog/blog-cover-dual.jpg', 'blog/blog-cover-dual.jpg'),
    ('public/uploads/blog/blog-cover-moq.jpg', 'blog/blog-cover-moq.jpg'),
    # 正文图（blog 目录）
    ('public/uploads/blog/blog-oem-timeline.jpg', 'blog/blog-oem-timeline.jpg'),
    ('public/uploads/blog/blog-dual-movement.jpg', 'blog/blog-dual-movement.jpg'),
    ('public/uploads/blog/blog-dual-colors.jpg', 'blog/blog-dual-colors.jpg'),
    ('public/uploads/blog/blog-plating.jpg', 'blog/blog-plating.jpg'),
    # 正文图（factory 目录，仓库里被 .railwayignore 排除，必须随脚本推到持久卷）
    ('public/uploads/factory/factory-design.jpg', 'factory/factory-design.jpg'),
    ('public/uploads/factory/premium-hero.jpg', 'factory/premium-hero.jpg'),
    ('public/uploads/factory/inspection.jpg', 'factory/inspection.jpg'),
    ('public/uploads/factory/real-assembly.jpg', 'factory/real-assembly.jpg'),
    ('public/uploads/factory/real-esd-test.jpg', 'factory/real-esd-test.jpg'),
    ('public/uploads/factory/trust-new.jpg', 'factory/trust-new.jpg'),
    ('public/uploads/factory/testing.jpg', 'factory/testing.jpg'),
    ('public/uploads/factory/real-warehouse.jpg', 'factory/real-warehouse.jpg'),
    ('public/uploads/factory/hero-grade.jpg', 'factory/hero-grade.jpg'),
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

    manifest = json.load(open(os.path.join(ROOT, 'blog-content/manifest.json'), encoding='utf-8'))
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
    print('线上文章:', len(ids), flush=True)
    known = set(p['slug'] for p in manifest['posts'])
    extra = set(ids) - known
    if extra:
        print('!! 线上有本次不在清单里的文章:', extra, flush=True)

    for p in manifest['posts']:
        html = open(os.path.join(ROOT, 'blog-content', p['html']), encoding='utf-8').read().strip()
        data = {
            'title': p['title'],
            'slug': p['slug'],
            'excerpt': p['excerpt'],
            'content': html,
            'author': 'JOEFOX Team',
            'active': 'on',
            'category': p.get('category', ''),
            'pinned_sent': '1',
        }
        if p.get('pinned'):
            data['pinned'] = 'on'
        if p['slug'] in ids:
            data['image'] = p['image']
            r = s.post(base + '/admin/blog/' + ids[p['slug']], data=data,
                       allow_redirects=True, timeout=120)
            action = 'UPDATE'
        else:
            data['image'] = p['image']
            r = s.post(base + '/admin/blog/add', data=data, allow_redirects=True, timeout=120)
            action = 'NEW'
        print('  %s %-45s %s' % (action, p['slug'], r.status_code), flush=True)
        # POST /admin/blog/:id 只认上传文件，封面路径要走单独的 image 接口
        pid = ids.get(p['slug']) or get_ids(s, base).get(p['slug'])
        ri = s.post('%s/admin/blog/%s/image' % (base, pid), data={'image': p['image']}, timeout=60)
        print('    cover %-45s %s %s' % (p['image'], ri.status_code,
              '' if ri.ok else ri.text[:100]), flush=True)

    # 3) 校验
    ids2 = get_ids(s, base)
    print('\n线上共 %d 篇：' % len(ids2), flush=True)
    for slug in ids2:
        page = s.get(base + '/blog/' + slug, timeout=60)
        n = len(page.text)
        print('  %s  %s  %d bytes' % (page.status_code, slug, n), flush=True)


if __name__ == '__main__':
    main()
