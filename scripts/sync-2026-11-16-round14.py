# -*- coding: utf-8 -*-
"""Round14 同步：12092 换封面 + 新增黑绿配色。

1) 上传 5 张新配色图（白底 1200x1600，四周留 10% 边距）
2) 更新 qz-12092：封面改成山景实拍、相册清空、5 个配色（新增 Black · Green）

用法：
  python3 scripts/sync-2026-11-16-round14.py           # 只上传图片
  python3 scripts/sync-2026-11-16-round14.py --data    # 图片 + 产品字段
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

B = 'https://www.joefoxwatch.com'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

PID = 'qz-12092'
names = ['12092-p20-v2-red', '12092-p20-v2-yellow', '12092-p20-v2-green',
         '12092-p20-v2-silver', '12092-p20-v2-gold']
files = [os.path.join('public/uploads/quartz', n + '.jpg') for n in names]
files = [f for f in files if os.path.exists(f)]

s = requests.Session()
r = s.post(B + '/admin/login', data={'username': 'admin', 'password': 'joefox2026'}, timeout=60)
print('登录:', r.status_code, flush=True)
if r.status_code >= 400:
    sys.exit('登录失败，终止')

print('待上传 %d 张' % len(files), flush=True)


def up(path):
    name = os.path.basename(path)
    for _ in range(5):
        try:
            with open(path, 'rb') as f:
                rr = s.post(B + '/admin/upload-image',
                            files={'file': (name, f, 'image/jpeg')},
                            data={'relpath': 'quartz/' + name}, timeout=180)
            if rr.status_code == 200:
                return name, True
        except Exception:
            pass
        time.sleep(1.5)
    return name, False


ok, bad = 0, []
with ThreadPoolExecutor(max_workers=3) as ex:
    for fu in as_completed([ex.submit(up, f) for f in files]):
        n, done = fu.result()
        ok += 1 if done else 0
        if not done:
            bad.append(n)
print('上传完成 %d/%d' % (ok, len(files)), '失败:', bad, flush=True)

if '--data' not in sys.argv:
    sys.exit(0)

db = json.load(open('data/db.json', encoding='utf-8'))
p = [x for x in db['products'] if x['id'] == PID][0]
sp = p.get('specs') or {}

form = {
    'title': p.get('title', ''),
    'name': p.get('name', ''),
    'model': p.get('model', ''),
    'series': p.get('series', 'quartz'),
    'category': p.get('category', ''),
    'movement': p.get('movement', ''),
    'japanese_option': p.get('japanese_option') or '',
    'moq_mono': str(p.get('moq_mono') or ''),
    'moq_mixed': str(p.get('moq_mixed') or ''),
    'colors': str(p.get('colors', 0)),
    'description': p.get('description', ''),
    'features': '\n'.join(p.get('features') or []),
    'gallery': '\n'.join(p.get('gallery') or []),
    'sort_order': str(p.get('sort_order', 999)),
    'image': p.get('image', ''),
    'band_type': p.get('band_type', 'steel'),
    'band_note': p.get('band_note', ''),
    'spec_thickness': sp.get('case_thickness', ''),
    'spec_diameter': sp.get('case_diameter', ''),
    'spec_band': sp.get('band_width', ''),
    'spec_weight': sp.get('weight', ''),
    'spec_crystal': sp.get('crystal', 'Mineral Glass'),
    'spec_case': sp.get('case', ''),
    'spec_strap': sp.get('strap', ''),
    'color_options_json': json.dumps(p.get('color_options', []), ensure_ascii=False),
}
for i, t in enumerate((p.get('tiers') or [])[:4]):
    form['tier_qty_%d' % i] = str(t.get('qty', ''))
    form['tier_price_%d' % i] = str(t.get('price', ''))

rr = s.post(B + '/admin/products/' + PID, data=form, timeout=120)
print('推送产品:', rr.status_code, flush=True)
if rr.status_code >= 400:
    sys.exit('产品推送失败')
