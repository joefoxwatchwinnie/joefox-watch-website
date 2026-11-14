# -*- coding: utf-8 -*-
"""分析石英系列色卡图（/uploads/quartz/*.jpg），输出 /tmp/color-analysis-quartz.json。
复用 build-color-model.py 的取样与分类逻辑，不做残片清理（石英图为白底独立图）。
"""
import json, os, sys, importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

spec = importlib.util.spec_from_file_location('bcm', os.path.join(ROOT, 'scripts', 'build-color-model.py'))
bcm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bcm)

db = json.load(open('data/db.json', encoding='utf-8'))
names = []
for p in db['products']:
    if p.get('series') != 'quartz':
        continue
    for co in p.get('color_options') or []:
        u = co.get('image') or ''
        if u.startswith('/uploads/quartz/'):
            names.append(u.split('/uploads/quartz/')[1])
names = sorted(set(names))
print(f'石英色卡图 {len(names)} 张', flush=True)

out = {}
for i, n in enumerate(names, 1):
    fp = os.path.join('public/uploads/quartz', n)
    if not os.path.exists(fp):
        continue
    try:
        res = bcm.analyze(fp)
    except Exception as e:
        print('ERR', n, e, flush=True)
        continue
    if res:
        out[n] = res
    if i % 100 == 0:
        print(f'  {i}/{len(names)}', flush=True)

json.dump(out, open('/tmp/color-analysis-quartz.json', 'w'), ensure_ascii=False, indent=1)
import collections
c = collections.Counter(v['strap']['bucket'] for v in out.values())
print('表带色分布:', c.most_common(12))
print(f'完成 {len(out)} 张 -> /tmp/color-analysis-quartz.json')
