#!/usr/bin/env python3
"""把 30m/50m/100m 文章的 V2 结构化正文同步到线上（含中文校对稿）。
先 railway up，再跑这个。"""
import urllib.request, urllib.parse, http.cookiejar, json, re, sys, os

BASE = 'https://www.joefoxwatch.com'
SLUG = 'watch-water-resistance-30m-50m-100m-buyers-guide'
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def post(path, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(BASE + path, data=body,
        headers={'Content-Type': 'application/x-www-form-urlencoded'})
    return op.open(req, timeout=90)

r = post('/admin/login', {'username': 'admin', 'password': 'joefox2026'})
if '/admin' not in r.url:
    print('LOGIN FAILED', r.url); sys.exit(1)
print('login ok')

# 用后台列表定位 id（线上 id 和本地不一定一致，按 slug 找）
html = op.open(BASE + '/admin/blog', timeout=60).read().decode('utf-8', 'ignore')
pid = None
for row in html.split('<tr>'):
    if SLUG in row:
        m = re.search(r'/admin/blog/([a-z0-9\-]+)"', row)
        if m:
            pid = m.group(1)
            break
if not pid:
    print('POST NOT FOUND IN ADMIN LIST'); sys.exit(1)
print('post id =', pid)

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
c = json.loads(os.popen("node -e \"process.stdout.write(JSON.stringify(require('./scripts/blog-water-v2.content.js')))\"").read())
db = json.load(open('data/db.json'))
p = next(x for x in db['posts'] if x.get('slug') == SLUG)

fields = {
    'title': p['title'],
    'slug': p['slug'],
    'excerpt': p['excerpt'],
    'content': c['content'],
    'content_zh': c['content_zh'],
    'related': ','.join(p.get('related', [])),
    'author': p['author'],
    'active': 'on',
}
r = post('/admin/blog/' + pid, fields)
print('update ->', r.url)

page = op.open(BASE + '/blog/' + SLUG, timeout=90).read().decode('utf-8', 'ignore')
checks = ['art-lede', 'art-tldr', 'art-quote', 'art-ratings', 'art-meter',
          'art-steps', 'art-claims', 'art-close', 'art-note',
          'Five Points to Include', 'Say this', '200 m+']
for ck in checks:
    print(('OK  ' if ck in page else 'MISS'), ck)
print('ZH leaked:', ('先记住三点' in page) or ('防水等级是采购方最先看' in page))
for u in ['blog-cover-water-rating', 'blog-water-crown', 'blog-water-rain', 'blog-water-testing']:
    q = op.open(BASE + '/assets/blog/%s.jpg' % u, timeout=60)
    print('IMG', q.status, q.headers.get('Content-Length'), u)
