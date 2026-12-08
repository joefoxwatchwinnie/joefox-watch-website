#!/usr/bin/env python3
"""Sync home-v2 content (2026-11-26) to live CMS:
banners(0,1) + hero-dual image, highlights, factory stats, pages meta (ALL keys, since
/admin/pages blanks any key whose field is missing)."""
import urllib.request, urllib.parse, http.cookiejar, json, sys

BASE = 'https://www.joefoxwatch.com'
IMG = '/Users/cc/WorkBuddy/2026-11-12-14-59-55/joefox-b2b/public/assets/brand/hero-dual.jpg'

cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def post_form(url, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/x-www-form-urlencoded'})
    return op.open(req, timeout=60)

def post_multipart(url, fields, file_field, file_path):
    import uuid
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    fn = file_path.split('/')[-1]
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{fn}"\r\nContent-Type: image/jpeg\r\n\r\n'.encode())
    parts.append(open(file_path, 'rb').read())
    parts.append(f'\r\n--{boundary}--\r\n'.encode())
    body = b''.join(parts)
    req = urllib.request.Request(url, data=body, headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})
    return op.open(req, timeout=120)

# login
r = post_form(BASE + '/admin/login', {'username': 'admin', 'password': 'joefox2026'})
html = r.read().decode('utf-8', 'ignore')
if '/admin' not in r.url and 'dashboard' not in html.lower():
    print('LOGIN FAILED', r.url); sys.exit(1)
print('login ok')

# 1) banners
fields = {
    'title_0': 'Watchmaking Done Right|Since 1990.',
    'subtitle_0': 'JOEFOX · Time, Well Made',
    'description_0': 'From individual components to final assembly, we pay attention to every detail that shapes quality, comfort and durability. 219 references, exported to over 20 countries.',
    'cta_text_0': 'Explore the Collection',
    'cta_link_0': '/products',
    'active_0': 'on',
    'title_1': 'Analogue hands.|Digital precision.',
    'subtitle_1': 'Dual-Movement · 74 References',
    'description_1': "Hands on the dial and a digital module behind the same glass — the arrangement the house is known for. Seventy-four references for different markets and styles.",
    'cta_text_1': 'Browse dual-movement',
    'cta_link_1': '/products?series=dual-movement',
    'active_1': 'on',
}
r = post_multipart(BASE + '/admin/banners', fields, 'image_1', IMG)
print('banners ->', r.url)

# 2) highlights
hl = [
    ('shield', 'Controlled Quality', 'Key production processes managed in-house, with a final inspection of every watch before packing.', 1),
    ('movement', 'Reliable Movements', 'Japanese quartz movements for stable timekeeping and easy maintenance.', 2),
    ('water', 'Everyday Water Resistance', 'Designed for daily exposure such as handwashing and rain — rated per model in the specifications.', 3),
]
data = {}
for i, (icon, title, desc, sort) in enumerate(hl):
    data[f'icon_{i}'] = icon; data[f'title_{i}'] = title; data[f'desc_{i}'] = desc; data[f'sort_{i}'] = sort
r = post_form(BASE + '/admin/highlights', data)
print('highlights ->', r.url)

# 3) factory stats (keep title/subtitle/content by not sending them)
stats = [('1990', 'Watchmaking Since'), ('80+', 'Team Members'), ('200,000+', 'Annual Capacity'), ('2,400 m²', 'Facility')]
data = {}
for i, (v, l) in enumerate(stats):
    data[f'stat_value_{i}'] = v; data[f'stat_label_{i}'] = l
r = post_form(BASE + '/admin/factory', data)
print('factory ->', r.url)

# 4) pages meta — ALL keys (handler blanks missing ones)
pages = json.load(open('/tmp/live-pages.json'))
pages['home'] = {
    'title': 'JOEFOX | Time, Well Made — Watch Manufacturer Since 1990',
    'meta_description': 'JOEFOX is a watch manufacturer with its own factory: 219 references of dual-movement sport and classic quartz watches, brand collections and OEM/ODM programs for importers, distributors and wholesalers in 20+ countries.'
}
pages['quartz'] = {'title': 'Quartz Watches Wholesale | JOEFOX B2B Catalog', 'meta_description': 'Wholesale quartz watches for global distributors and retailers. Japanese movement, IP68 waterproof, OEM/ODM supported.'}
pages['dual'] = {'title': 'Dual-Movement Watches Wholesale | JOEFOX B2B Catalog', 'meta_description': 'Wholesale analog-digital dual movement watches. FOB tier prices from 100 pcs, OEM/ODM and private label supported by JOEFOX watch factory.'}
data = {}
for k, v in pages.items():
    data[f'title_{k}'] = v['title']; data[f'desc_{k}'] = v['meta_description']
r = post_form(BASE + '/admin/pages', data)
print('pages ->', r.url)

# verify
home = op.open(BASE + '/', timeout=60).read().decode('utf-8', 'ignore')
checks = ['Watchmaking Done Right', 'Time, Well Made', 'Over Three Decades', 'A Good Watch Proves Itself', 'A Factory You Can See', 'Your Brand. Our Watchmaking Experience', 'Start with a Sample', 'Controlled Quality', '1990']
for c in checks:
    print(('OK  ' if c in home else 'MISS'), c)
old = ['A Watch House in Guangzhou', 'one address', 'Judged at the wrist', 'not on the sheet', 'built on patience']
for c in old:
    print(('GONE' if c not in home else 'STILL THERE'), c)
