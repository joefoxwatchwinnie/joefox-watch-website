# -*- coding: utf-8 -*-
"""仅推送产品数据（颜色/表带/加价/图册/价格档），不传图、不动博客。"""
import json, os, time
import requests

B = 'https://www.joefoxwatch.com'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

s = requests.Session()
r = s.post(B + '/admin/login', data={'username': 'admin', 'password': 'joefox2026'}, timeout=40)
print('登录:', r.status_code, flush=True)

db = json.load(open('data/db.json', encoding='utf-8'))
prods = db['products']
print(f'产品 {len(prods)} 款', flush=True)

ok, fail = 0, []
for i, p in enumerate(prods, 1):
    sp = p.get('specs') or {}
    fields = {
        'title': p.get('title', ''), 'name': p.get('name', ''), 'model': p.get('model', ''),
        'series': p.get('series', 'dual-movement'), 'category': p.get('category', ''),
        'movement': p.get('movement', ''), 'japanese_option': p.get('japanese_option', '') or '',
        'gold_option': p.get('gold_option', '') or '',
        'moq_mono': p.get('moq_mono', '') or '', 'moq_mixed': p.get('moq_mixed', '') or '',
        'colors': str(p.get('colors', 0)),
        'description': p.get('description', ''),
        'features': '\n'.join(p.get('features') or []),
        'gallery': '\n'.join(p.get('gallery') or []),
        'sort_order': str(p.get('sort_order', 999)),
        'active': 'on',
        'image': p.get('image', ''),
        'band_type': p.get('band_type', 'steel'),
        'band_note': p.get('band_note', ''),
        'spec_thickness': sp.get('case_thickness', ''), 'spec_diameter': sp.get('case_diameter', ''),
        'spec_band': sp.get('band_width', ''), 'spec_weight': sp.get('weight', ''),
        'spec_crystal': sp.get('crystal', 'Mineral Glass'), 'spec_case': sp.get('case', ''),
        'spec_strap': sp.get('strap', ''),
        'color_options_json': json.dumps(p.get('color_options', []), ensure_ascii=False),
    }
    for j, t in enumerate((p.get('tiers') or [])[:4]):
        fields[f'tier_qty_{j}'] = str(t.get('qty', ''))
        fields[f'tier_price_{j}'] = str(t.get('price', ''))
    for attempt in range(3):
        try:
            r = s.post(B + '/admin/products/' + p['id'], data=fields, timeout=90)
            if r.status_code == 200:
                ok += 1
                break
            fail.append((p['id'], r.status_code))
        except Exception as e:
            fail.append((p['id'], str(e)[:40]))
        time.sleep(1.5)
    if i % 30 == 0:
        print(f'  {i}/{len(prods)} 成功{ok}', flush=True)

print(f'完成: {ok}/{len(prods)}, 失败 {len(fail)}', flush=True)
for f in fail[:10]:
    print('  FAIL', f, flush=True)
