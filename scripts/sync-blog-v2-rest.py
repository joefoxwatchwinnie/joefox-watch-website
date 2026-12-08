#!/usr/bin/env python3
"""把博客 V2 结构化排版同步到线上（6 篇，其余字段不动，只覆盖 content）。
先 railway up，再跑。"""
import urllib.request, urllib.parse, http.cookiejar, json, re, sys, os

BASE = 'https://www.joefoxwatch.com'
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

html = op.open(BASE + '/admin/blog', timeout=60).read().decode('utf-8', 'ignore')
rows = html.split('<tr>')
def find_id(slug):
    for row in rows:
        if '<code>' + slug + '</code>' in row:
            m = re.search(r'/admin/blog/([a-z0-9\-]+)"', row)
            if m: return m.group(1)
    return None

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
mod = json.loads(os.popen("node -e \"process.stdout.write(JSON.stringify(require('./scripts/blog-restructure.js')))\"").read())
db = json.load(open('data/db.json'))
by_slug = {p['slug']: p for p in db['posts']}

for slug, content in mod.items():
    pid = find_id(slug)
    if not pid:
        print('SKIP (no id)', slug); continue
    p = by_slug[slug]
    fields = {
        'title': p['title'], 'slug': p['slug'], 'excerpt': p['excerpt'],
        'content': content, 'author': p['author'], 'active': 'on',
        'related': ','.join(p.get('related', [])),
    }
    if p.get('content_zh'):
        fields['content_zh'] = p['content_zh']
    post('/admin/blog/' + pid, fields)
    page = op.open(BASE + '/blog/' + slug, timeout=90).read().decode('utf-8', 'ignore')
    flags = [k for k in ['art-lede', 'art-tldr', 'art-steps', 'art-rows', 'art-faq', 'art-donts', 'art-tbl', 'art-close'] if k in page]
    print('OK ', slug, '->', pid, '|', ','.join(flags))
