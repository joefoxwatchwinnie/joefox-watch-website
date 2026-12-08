#!/usr/bin/env python3
"""Publish the water-resistance article to the live CMS via the admin form.
Run AFTER railway up (content_zh / related fields need the new code)."""
import urllib.request, urllib.parse, http.cookiejar, json, sys

BASE = 'https://www.joefoxwatch.com'
SLUG = 'watch-water-resistance-30m-50m-100m-buyers-guide'
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def post(path, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(BASE + path, data=body,
        headers={'Content-Type': 'application/x-www-form-urlencoded'})
    return op.open(req, timeout=60)

r = post('/admin/login', {'username': 'admin', 'password': 'joefox2026'})
if '/admin' not in r.url:
    print('LOGIN FAILED', r.url); sys.exit(1)
print('login ok')

db = json.load(open('data/db.json'))
p = next(x for x in db['posts'] if x.get('slug') == SLUG)
fields = {
    'title': p['title'],
    'slug': p['slug'],
    'excerpt': p['excerpt'],
    'content': p['content'],
    'content_zh': p['content_zh'],
    'related': ','.join(p.get('related', [])),
    'category': p['category'],
    'author': p['author'],
    'image': p['image'],
}
r = post('/admin/blog/add', fields)
print('create ->', r.url)

page = op.open(BASE + '/blog/' + SLUG, timeout=60).read().decode('utf-8', 'ignore')
checks = ['30 m, 50 m or 100 m', 'Water resistance', '30 m', 'Not a diving depth',
          'blog-cover-water-rating.jpg', 'blog-water-crown.jpg', 'blog-water-rain.jpg',
          'blog-water-testing.jpg', 'Five Points to Include',
          'OEM Watch Manufacturing Process', 'A 12-Point Checklist']
for c in checks:
    print(('OK  ' if c in page else 'MISS'), c)
print('ZH leaked:', '先记住三点' in page or '防水等级不等于' in page)
for u in ['/assets/blog/blog-cover-water-rating.jpg', '/assets/blog/blog-water-crown.jpg',
          '/assets/blog/blog-water-rain.jpg', '/assets/blog/blog-water-testing.jpg']:
    q = op.open(BASE + u, timeout=30)
    print('IMG', q.status, q.headers.get('Content-Length'), u)
