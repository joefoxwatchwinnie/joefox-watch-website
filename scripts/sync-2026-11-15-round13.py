# -*- coding: utf-8 -*-
"""Round13 同步：石英配色图整理结果 + 加价修正。

1) 上传本轮重做过的石英配色图（单表白底 1200x1600）
2) 更新受影响的款式：color_options（含逐色加价/色名）、主图、相册、颜色数
3) 12092 主图改为白底实拍，原山景实拍进相册

用法：
  python3 scripts/sync-2026-11-15-round13.py            # 只上传图片
  python3 scripts/sync-2026-11-15-round13.py --data     # 图片 + 产品字段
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
r = s.post(B + '/admin/login', data={'username': 'admin', 'password': 'joefox2026'}, timeout=60)
print('登录:', r.status_code, flush=True)
if r.status_code >= 400:
    sys.exit('登录失败，终止')

db = json.load(open('data/db.json', encoding='utf-8'))

# ---------- 1. 图片 ----------
IMAGES = """12085-p17-c6 12085-p17-c7 12085-p17-c8 12085-p17-c9
12092-p20-c2 12092-p20-c3 12092-p20-c4 12092-p20-c5
9036-p30-c1 9036-p30-c2 9036-p30-c3 9036-p30-c4 9036-p30-c6 9036-p30-c14
9073-p33-c3 9073-p33-c6
9133-p40-c2 9133-p40-c3 9133-p40-c4 9133-p40-c5 9133-p40-c6
9313-p75-c1 9315-p77-c2 9315-p77-c3 9315-p77-c4
9316-p78-c3 9316-p78-c4 9316-p78-c5 9316-p78-c6
9379-p109-c1 9379-p109-c2 9379-p109-c3 9379-p109-c4 9379-p109-c5 9379-p109-c6 9379-p109-c7
9381-p116-c2 9381-p116-c3 9381-p116-c4 9381-p116-c5 9381-p116-c6
9385-p120-c3 9385-p120-c4 9385-p120-c5 9385-p120-c6
9412-p137-c3 9412-p137-c4 9412-p137-c5 9412-p137-c8 9412-p137-c9 9412-p137-c10""".split()
files = [os.path.join('public/uploads/quartz', n + '.jpg') for n in IMAGES]
files = [f for f in files if os.path.exists(f)]
print('待上传图片 %d 张' % len(files), flush=True)


def up(path):
    name = os.path.basename(path)
    for attempt in range(4):
        try:
            with open(path, 'rb') as f:
                rr = s.post(B + '/admin/upload-image',
                            files={'file': (name, f, 'image/jpeg')},
                            data={'relpath': 'quartz/' + name}, timeout=180)
            if rr.status_code == 200:
                return name, 200
        except Exception:
            pass
        time.sleep(1.5 * (attempt + 1))
    return name, 0


ok, fail = 0, []
t0 = time.time()
with ThreadPoolExecutor(max_workers=6) as ex:
    for fu in as_completed([ex.submit(up, f) for f in files]):
        name, code = fu.result()
        ok += code == 200
        if code != 200:
            fail.append(name)
print('图片完成: %d/%d 失败 %d 用时 %.0fs' % (ok, len(files), len(fail), time.time() - t0), flush=True)
for f in fail:
    print('  FAIL', f, flush=True)

if '--data' not in sys.argv:
    sys.exit(0)

# ---------- 2. 产品字段 ----------
IDS = ['qz-12092', 'qz-9316', 'qz-9255', 'qz-9133', 'qz-9133-p40',
       'qz-9381', 'qz-9385', 'qz-9412',
       'qz-12081', 'qz-12082', 'qz-12085', 'qz-12088']
by = {p['id']: p for p in db['products']}
ok2, fail2 = 0, []
for pid in IDS:
    p = by.get(pid)
    if not p:
        print('  跳过（不存在）', pid)
        continue
    sp = p.get('specs') or {}
    fields = {
        'title': p.get('title', ''), 'name': p.get('name', ''), 'model': p.get('model', ''),
        'series': p.get('series', 'quartz'), 'category': p.get('category', ''),
        'movement': p.get('movement', ''), 'japanese_option': p.get('japanese_option', '') or '',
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
    done = False
    for attempt in range(3):
        try:
            rr = s.post(B + '/admin/products/' + pid, data=fields, timeout=120)
            if rr.status_code == 200:
                ok2 += 1
                done = True
                break
        except Exception as e:
            fail2.append((pid, str(e)[:40]))
        time.sleep(1.5)
    if not done and not any(f[0] == pid for f in fail2):
        fail2.append((pid, 'http'))
    print('  %s %s colors=%d' % (pid, 'OK' if done else 'FAIL', p.get('colors', 0)), flush=True)

print('产品完成: %d/%d 失败 %d' % (ok2, len(IDS), len(fail2)), flush=True)
for f in fail2:
    print('  FAIL', f, flush=True)
