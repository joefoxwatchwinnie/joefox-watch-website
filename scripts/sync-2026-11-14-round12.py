# -*- coding: utf-8 -*-
"""Round12 同步：石英图残片清理结果 + 表带材质备注 + 实心钢带加价设置。

1) 上传 data/backup-quartz-before-clean 里出现过的文件名（= 被清理过的图）
2) settings.solid_band_sur = 8
3) 145 个石英钢带款的 band_note（合金包边带 / 实心钢带）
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

s = requests.Session()
r = s.post(B + '/admin/login', data={'username': 'admin', 'password': 'joefox2026'}, timeout=40)
print('登录:', r.status_code, flush=True)

db = json.load(open('data/db.json', encoding='utf-8'))

# ---------- 1. 图片 ----------
bak = 'data/backup-12056-before-clean'
names = sorted(os.listdir(bak)) if os.path.isdir(bak) else []
files = [os.path.join('public/uploads/quartz', n) for n in names
         if os.path.exists(os.path.join('public/uploads/quartz', n))]
only = sys.argv[1] if len(sys.argv) > 1 else None
if only:
    files = files[:int(only)]
print('待上传图片 %d 张' % len(files), flush=True)


def up(path):
    name = os.path.basename(path)
    for attempt in range(4):
        try:
            with open(path, 'rb') as f:
                rr = s.post(B + '/admin/upload-image',
                            files={'file': (name, f, 'image/jpeg')},
                            data={'relpath': 'quartz/' + name}, timeout=120)
            if rr.status_code == 200:
                return name, 200
        except Exception:
            pass
        time.sleep(1.5 * (attempt + 1))
    return name, 0


ok, fail = 0, []
t0 = time.time()
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = [ex.submit(up, f) for f in files]
    for i, fu in enumerate(as_completed(futs), 1):
        name, code = fu.result()
        if code == 200:
            ok += 1
        else:
            fail.append(name)
        if i % 100 == 0:
            print('  图片 %d/%d 成功 %d 用时 %.0fs' % (i, len(files), ok, time.time() - t0), flush=True)
print('图片完成: %d/%d 失败 %d' % (ok, len(files), len(fail)), flush=True)
for f in fail[:10]:
    print('  FAIL', f, flush=True)

# ---------- 2. 设置 ----------
r = s.post(B + '/admin/settings', data={'solid_band_sur': '8', 'smtp_secure': '1'}, timeout=40)
print('设置 solid_band_sur: ', r.status_code, flush=True)

# ---------- 3. 表带备注 ----------
targets = [p for p in db['products']
           if p.get('series') == 'quartz' and p.get('band_type') == 'steel']
print('待更新表带备注 %d 款' % len(targets), flush=True)
ok2, fail2 = 0, []
for i, p in enumerate(targets, 1):
    sp = p.get('specs') or {}
    fields = {
        'title': p.get('title', ''), 'name': p.get('name', ''), 'model': p.get('model', ''),
        'series': p.get('series', 'quartz'), 'category': p.get('category', ''),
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
        fields['tier_qty_%d' % j] = str(t.get('qty', ''))
        fields['tier_price_%d' % j] = str(t.get('price', ''))
    for attempt in range(3):
        try:
            rr = s.post(B + '/admin/products/' + p['id'], data=fields, timeout=90)
            if rr.status_code == 200:
                ok2 += 1
                break
            fail2.append((p['id'], rr.status_code))
        except Exception as e:
            fail2.append((p['id'], str(e)[:40]))
        time.sleep(1.2)
    if i % 30 == 0:
        print('  产品 %d/%d 成功 %d' % (i, len(targets), ok2), flush=True)

print('产品完成: %d/%d 失败 %d' % (ok2, len(targets), len(fail2)), flush=True)
for f in fail2[:10]:
    print('  FAIL', f, flush=True)
