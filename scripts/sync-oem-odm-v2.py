# -*- coding: utf-8 -*-
"""同步 OEM 页改版到线上（2026-12-04）。

改动：
  1. 服务卡片 3 -> 6 张（Custom Dial / Logo Engraving / Case & Product Development /
     Custom Packaging / Custom Hands & Indexes / Pre-production Sampling）
  2. moq: '100-300 pcs'（后台原值，本地已同步，这里再兜底一次）
  3. 6 张卡片图片通过 /admin/oem 重新上传（multer 生成 uuid 名，路径统一 /uploads/<uuid>.jpg）

用法：
  python3 scripts/sync-oem-odm-v2.py                    # 同步到生产
  python3 scripts/sync-oem-odm-v2.py --base http://127.0.0.1:3124
"""
import argparse
import os
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER, PASS = 'admin', 'joefox2026'

# (卡片标题, 描述, 本地图片路径)
SERVICES = [
    ('Custom Dial',
     'Logo printing, color matching and dial texture customization on existing models.',
     'public/uploads/oem/dial2.jpg'),
    ('Logo Engraving',
     'Case back, buckle and crown laser engraving with your brand mark.',
     'public/uploads/oem/engraving.jpg'),
    ('Case & Product Development',
     'New case shape, dimensions and full product design from your drawings or a concept.',
     'public/uploads/oem/modification.jpg'),
    ('Custom Hands & Indexes',
     'Bespoke hand shapes, applied indexes and dial finishing for a unique look.',
     'public/uploads/oem/oem-hands-indexes.jpg'),
    ('Pre-production Sampling',
     'Photo and physical samples approved before bulk production begins.',
     'public/uploads/oem/oem-sampling.jpg'),
    ('Mass Production',
     'Bulk assembly, final inspection and packing after your sample is approved.',
     'public/uploads/oem/oem-mass-production.jpg'),
]

MOQ = '100-300 pcs'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://www.joefoxwatch.com')
    args = ap.parse_args()
    base = args.base.rstrip('/')

    s = requests.Session()
    # 登录
    r = s.post(base + '/admin/login', data={'username': USER, 'password': PASS}, timeout=60, allow_redirects=False)
    if r.status_code not in (200, 302):
        print('LOGIN FAILED', r.status_code)
        sys.exit(1)
    # 用一次带 cookie 的 GET 确认登录态
    r = s.get(base + '/admin/oem', timeout=60)
    if 'OEM' not in r.text and 'oem' not in r.text.lower():
        print('LOGIN VERIFY FAILED')
        sys.exit(1)
    print('login ok')

    # 组装 multipart：service_count + 6*(title/desc/image)
    data = {'service_count': str(len(SERVICES)), 'moq': MOQ}
    files = []
    for i, (title, desc, img) in enumerate(SERVICES):
        data[f'service_title_{i}'] = title
        data[f'service_desc_{i}'] = desc
        files.append((f'service_image_{i}', (os.path.basename(img), open(os.path.join(ROOT, img), 'rb'), 'image/jpeg')))

    r = s.post(base + '/admin/oem', data=data, files=files, timeout=120, allow_redirects=False)
    print('POST /admin/oem ->', r.status_code)
    if r.status_code not in (200, 302):
        print(r.text[:800])
        sys.exit(1)

    # 校验
    r = s.get(base + '/admin/oem', timeout=60)
    for t in ['Case & Product Development', 'Custom Hands & Indexes', 'Pre-production Sampling', 'Mass Production']:
        print(('  OK  ' if t in r.text else '  MISS'), t)
    if 'Custom Packaging' in r.text:
        print('  WARN Custom Packaging still present')
    else:
        print('  OK   Custom Packaging removed')
    if '100-300 pcs' in r.text:
        print('  OK   moq=100-300 pcs')
    else:
        print('  MISS moq')
    print('done')


if __name__ == '__main__':
    main()
