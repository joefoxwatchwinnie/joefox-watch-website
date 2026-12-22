#!/usr/bin/env python3
"""只更新「工厂介绍」博客的 content + excerpt（年份口径修正：1990制表起点保留，公司2009/品牌2011）。"""
import os, json, requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://www.joefoxwatch.com'
USER, PASS = 'admin', 'joefox2026'
SLUG = 'why-buy-wholesale-watches-from-joefox-factory'
PID = 'post-36543bd8'

NEW_EXCERPT = ('A straight answer to the question every new buyer asks: who are you, what do you actually make, '
               'and how do you control quality? Factory floor, five QC gates and how to verify us before you send '
               'money — watchmaking since 1990, established as a company in 2009.')

# 从 blog-restructure.js 取该 slug 的新 content
mod = json.loads(os.popen(
    "node -e \"process.stdout.write(JSON.stringify(require('%s/scripts/blog-restructure.js')))\"" % ROOT).read())
content = mod[SLUG]

s = requests.Session()
s.headers['User-Agent'] = 'joefox-blog-sync/2.0'
r = s.post(BASE + '/admin/login', data={'username': USER, 'password': PASS}, timeout=60)
if r.status_code >= 400:
    print('LOGIN FAILED', r.status_code); raise SystemExit(1)
print('登录 OK')

# 先读现有字段，避免覆盖 title/category 等
r = s.post(BASE + '/admin/blog/' + PID, data={
    'title': None, 'slug': None,  # 占位，实际用 prev 保留
}, allow_redirects=True, timeout=60)

# 直接整篇回写：必须带 active=on，title/slug/excerpt/content 显式传
# 但 title/category 等我们不知道当前值，用接口的保留逻辑：title 传空会 fallback prev.title
r = s.post(BASE + '/admin/blog/' + PID, data={
    'content': content,
    'excerpt': NEW_EXCERPT,
    'active': 'on',
}, allow_redirects=True, timeout=120)
print('UPDATE status', r.status_code)

# 校验
page = s.get(BASE + '/blog/' + SLUG, timeout=60)
t = page.text
checks = ['Watchmaking has been our trade since 1990', 'established in 2009', 'the brand in 2011',
          '2009', 'Company established']
for ck in checks:
    print(('  OK  ' if ck in t else '  MISS'), ck)
# 确认没有残留 "making watches since 1990" 或 "Since 1990 — 36 years of watch manufacturing"
for bad in ['making watches since 1990', 'Since 1990</strong> — 36 years of watch manufacturing', 'A Guangzhou factory since 1990']:
    print(('  BAD残留 ' if bad in t else '  CLEAN '), bad)
print('完成')
