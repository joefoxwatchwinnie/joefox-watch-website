#!/usr/bin/env python3
"""创建「表带材质科普」博客（含中文校对稿）。图片随代码已 railway up，本脚本只写 db.json。"""
import urllib.request, urllib.parse, http.cookiejar, json, re, sys, os

BASE = 'https://www.joefoxwatch.com'
SLUG = 'watch-strap-materials-steel-silicone-pu-nylon-buyers-guide'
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

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
c = json.loads(os.popen("node -e \"process.stdout.write(JSON.stringify(require('./scripts/blog-strap-materials.content.js')))\"").read())

# 检查是否已存在（幂等）
html = op.open(BASE + '/admin/blog', timeout=60).read().decode('utf-8', 'ignore')
pid = None
for row in html.split('<tr>'):
    if SLUG in row:
        m = re.search(r'/admin/blog/([a-z0-9\-]+)"', row)
        if m:
            pid = m.group(1)
            break

fields = {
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
if pid:
    r = post('/admin/blog/' + pid, fields)
    print('UPDATE ->', r.url, 'id', pid)
else:
    r = post('/admin/blog/add', fields)
    print('CREATE ->', r.url)

page = op.open(BASE + '/blog/' + SLUG, timeout=90).read().decode('utf-8', 'ignore')
checks = ['art-lede', 'art-tldr', 'art-quote', 'art-ratings', 'art-meter',
          'art-steps', 'art-claims', 'art-close', 'art-note',
          'Five Points to Write Into the Strap Spec', 'Say this',
          'Silicone', 'Nylon', 'PU / Resin', 'Steel']
for ck in checks:
    print(('OK  ' if ck in page else 'MISS'), ck)
print('ZH leaked:', ('先记住三点' in page) or ('表带是顾客每天都要碰' in page))
for u in ['blog-cover-strap-materials', 'blog-strap-steel', 'blog-strap-silicone']:
    q = op.open(BASE + '/assets/blog/%s.jpg' % u, timeout=60)
    print('IMG', q.status, q.headers.get('Content-Length'), u)
