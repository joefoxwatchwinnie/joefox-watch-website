#!/usr/bin/env python3
"""从本地备份完整重建生产库 qz-9153（Wrangler）——修复误传空表单造成的字段清空。"""
import json
import sys

import requests

BASE = 'https://www.joefoxwatch.com'
USER, PASS = 'admin', 'joefox2026'
BACKUP = '/tmp/qz-9153-backup.json'

p = json.load(open(BACKUP))

body = {
    'model': p['model'],
    'name': p['name'],
    'title': p.get('title', ''),
    'series': p['series'],
    'category': p.get('category', ''),
    'movement': p.get('movement', ''),
    'japanese_option': p.get('japanese_option', ''),
    'moq_mono': p.get('moq_mono', ''),
    'moq_mixed': p.get('moq_mixed', ''),
    'colors': str(p.get('colors', len(p.get('color_options', [])))),
    'description': p.get('description', ''),
    'features': '\n'.join(p.get('features', [])),
    'gallery': '\n'.join(p.get('gallery', [])),
    'band_type': p.get('band_type', 'steel'),
    'band_note': p.get('band_note', ''),
    'sort_order': str(p.get('sort_order', 0)),
    'stock_ready': '0',
    'active': 'on',
}
sp = p.get('specs', {})
body.update({
    'spec_thickness': sp.get('case_thickness', ''),
    'spec_diameter': sp.get('case_diameter', ''),
    'spec_band': sp.get('band_width', ''),
    'spec_weight': sp.get('weight', ''),
    'spec_crystal': sp.get('crystal', ''),
    'spec_case': sp.get('case', ''),
    'spec_strap': sp.get('strap', ''),
})
for i, t in enumerate(p.get('tiers', [])[:4]):
    body[f'tier_qty_{i}'] = str(t['qty'])
    body[f'tier_price_{i}'] = str(t['price'])
body['color_options_json'] = json.dumps(p.get('color_options', []), ensure_ascii=False)
body['id'] = 'qz-9153'
body['image'] = p.get('image', '')

s = requests.Session()
s.headers['User-Agent'] = 'joefox-restore/1.0'
r = s.post(BASE + '/admin/login', data={'username': USER, 'password': PASS}, timeout=60)
assert r.status_code < 400, 'login failed'
# 第一步：add 建壳（自定义 ID + 主图；db.addProduct 会丢 color_options/category 等）
r = s.post(BASE + '/admin/products/add', data=body, timeout=120, allow_redirects=True)
print('add POST:', r.status_code)
# 第二步：update 补全全量字段（parseProductBody 支持逐色 JSON / category / band_*）
r = s.post(BASE + '/admin/products/qz-9153', data=body, timeout=120, allow_redirects=True)
print('update POST:', r.status_code)

# 验证
page = s.get(BASE + '/product/qz-9153', timeout=60)
print('PDP 状态:', page.status_code, '|', len(page.text), 'bytes')
ok = page.status_code == 200
for kw in ['Wrangler', '9153', 'Luminous', '15']:
    print(('  OK  ' if kw in page.text else '  MISS'), kw)
edit = s.get(BASE + '/admin/products?edit=qz-9153', timeout=120)
import re
m = re.findall(r'<input[^>]*name="name"[^>]*value="([^"]*)"', edit.text)
print('编辑表单 name 字段:', m)
cat = s.get(BASE + '/products', timeout=60)
mm = re.search(r'(\d+) models found', cat.text)
print('目录总数:', mm.group(1) if mm else '?')
sys.exit(0 if ok else 1)
