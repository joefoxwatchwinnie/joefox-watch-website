#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""颜色一致性修正 round9：
1) 应用人工目检决策（本脚本内嵌 MANUAL 表）+ 高置信自动改名（/tmp/color-audit/auto.json）
2) Silver 一律 sur=0
3) 改名项 sur：树脂/皮带款全 0；金属款继承本款非银色主流 sur（无参照时有 Silver→dm10/qz8，无 Silver→0）
4) colors 数量修正 + dm-3010 重建
先备份 data/db.json -> data/.backup-round9.json；--push 同步生产。
"""
import json, os, sys, statistics
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

# ---- 人工目检决策 (pid, idx) -> 新名字（pid/idx 以 /tmp/color-audit/rest.json 实际条目为准）----
MANUAL = {
    # 第1页：彩色树脂/皮带学生表
    ('dm-2812', 5): 'Red', ('dm-2112', 1): 'Red', ('dm-2815', 2): 'Green',
    ('dm-2815', 4): 'Orange', ('dm-2815', 5): 'Brown', ('dm-2808', 1): 'Green',
    ('dm-2810', 1): 'Red', ('dm-2550', 2): 'Orange',
    ('dm-2606', 1): 'Blue', ('dm-2635', 3): 'Brown',
    ('dm-2636', 2): 'Orange', ('dm-2636B', 0): 'Orange', ('dm-2637', 6): 'Orange',
    ('dm-2814', 3): 'Grey', ('dm-2814', 4): 'Green',
    ('dm-1614E', 1): 'Blue', ('dm-1614E', 2): 'Green', ('dm-1614E', 3): 'Orange',
    ('dm-1614E', 5): 'Grey', ('dm-1614E', 6): 'Beige', ('dm-1614', 6): 'Grey',
    ('dm-2112B', 3): 'Red', ('dm-2112B', 6): 'Black', ('dm-2112B', 7): 'Yellow',
    ('dm-2113', 5): 'Red', ('dm-2113', 7): 'Yellow',
    ('dm-2809', 0): 'Grey', ('dm-2809', 1): 'Red',
    # 第2页：钢带款明确错误
    ('dm-2309', 3): 'Gold', ('dm-1982', 0): 'Black', ('dm-1982', 4): 'Brown',
    ('dm-2309B', 5): 'Gold', ('dm-1943C', 4): 'Gold', ('dm-2310', 6): 'Silver',
    ('dm-2460', 5): 'Gold', ('dm-2539', 6): 'Black',
    ('dm-1934D', 2): 'Yellow', ('dm-1934D', 5): 'Red', ('dm-1934D', 6): 'Orange',
    ('dm-1942', 3): 'Two-Tone Gold',
    # 第4页
    ('qz-9055', 5): 'Rose Gold',
    ('qz-9073', 5): 'Two-Tone Gold', ('qz-9073', 6): 'Two-Tone Gold',
    ('qz-9073-p33', 5): 'Two-Tone Gold', ('qz-9073-p33', 6): 'Two-Tone Gold',
    # 第5页：玫金女表（全玫金误标间玫/银/间金）
    ('qz-9303', 11): 'Rose Gold',
    ('qz-9304', 5): 'Rose Gold', ('qz-9304', 7): 'Rose Gold',
    ('qz-9318', 6): 'Rose Gold', ('qz-9318', 7): 'Rose Gold',
    ('qz-9350', 8): 'Rose Gold', ('qz-9350', 9): 'Rose Gold',
    ('qz-9361', 6): 'Gold',
    ('qz-9363', 8): 'Rose Gold', ('qz-9363', 9): 'Rose Gold',
    ('qz-9374', 6): 'Rose Gold', ('qz-9374', 7): 'Rose Gold',
    ('qz-9314', 7): 'Rose Gold',
    ('qz-9315', 2): 'Gold', ('qz-9315', 5): 'Rose Gold',
    ('qz-9310', 6): 'Rose Gold', ('qz-9312', 11): 'Two-Tone Rose Gold',
    ('qz-9313', 3): 'Rose Gold', ('qz-9313', 4): 'Rose Gold',
    # 第6页
    ('qz-9322', 5): 'Rose Gold', ('qz-9322', 6): 'Rose Gold',
    ('qz-9323', 3): 'Rose Gold',
    ('qz-9324', 5): 'Rose Gold', ('qz-9324', 7): 'Rose Gold',
    ('qz-9328', 6): 'Rose Gold', ('qz-9358', 8): 'Rose Gold',
    ('qz-9364', 9): 'Rose Gold', ('qz-9372', 4): 'Rose Gold',
    ('qz-9374-p108', 6): 'Rose Gold', ('qz-9374-p108', 7): 'Rose Gold',
    ('qz-9383', 5): 'Rose Gold', ('qz-9383', 6): 'Rose Gold',
    ('qz-9393', 5): 'Rose Gold', ('qz-9393', 6): 'Rose Gold',
    # 第7页
    ('qz-9401', 7): 'Two-Tone Gold',
}

# 目检后修正：qz-9328 #7 实际是间玫金（银+玫金相间带）
MANUAL[('qz-9328', 6)] = 'Two-Tone Rose Gold'

# 目检后回退：自动改名误判（银带金盘的间金表，保留 Two-Tone Gold 原名原价）
REVERT = {
    ('dm-1976', 3): 10, ('dm-1971B', 1): 0, ('dm-1951', 4): 0, ('dm-1952', 4): 0,
    ('dm-1952B', 4): 0, ('dm-1965', 6): 0, ('dm-1972', 3): 10, ('dm-1978', 2): 0,
    ('dm-1978C', 2): 0, ('dm-1989C', 6): 0,
    ('qz-9102', 4): 0, ('qz-9105', 4): 0, ('qz-9107', 4): 0, ('qz-9112', 4): 0,
    ('qz-9073', 3): 0, ('qz-9073-p33', 3): 0, ('qz-9129-p42', 3): 0,
    ('qz-9152', 3): 0, ('qz-9152', 4): 0,
    ('qz-9156', 4): 0, ('qz-9156-p46', 4): 0,
}

# 目检后改名：彩色硅胶带不用 Gold，用实际颜色
PATCH = {('dm-2812', 6): ('Yellow', 0), ('dm-1614', 7): ('Orange', 0)}

RESIN_PIDS = {'dm-2812', 'dm-2112', 'dm-2112B', 'dm-2113', 'dm-2815', 'dm-2808',
              'dm-2810', 'dm-2550', 'dm-2635', 'dm-2636', 'dm-2636B', 'dm-2637',
              'dm-2814', 'dm-1614E', 'dm-1614', 'dm-2809', 'dm-1934D'}


def main():
    apply = '--apply' in sys.argv
    push = '--push' in sys.argv
    db = json.load(open('data/db.json', encoding='utf-8'))
    prods = {p['id']: p for p in db['products']}
    changes = []  # (pid, idx, old, new, img, sur_old, sur_new)

    # 收集改名项
    auto = json.load(open('/tmp/color-audit/auto.json'))  # [pid, idx, old, new, img]
    todo = []
    for pid, idx, old, new, img in auto:
        todo.append((pid, idx, old, new, img))
    for (pid, idx), new in MANUAL.items():
        if new is None:
            continue
        c = prods[pid]['color_options'][idx]
        todo.append((pid, idx, c['name'], new, c['image']))

    # 回退项不进入改名流程
    todo_all = list(todo)
    todo = [t for t in todo if (t[0], t[1]) not in REVERT]

    for pid, idx, old, new, img in todo:
        p = prods[pid]
        c = p['color_options'][idx]
        if pid in RESIN_PIDS:
            sur = 0                       # 树脂/硅胶/皮带款一律不加价
        elif (new or '').lower() == 'silver':
            sur = 0                       # 银色是基础价
        elif 'silver' in (old or '').lower():
            # 银→金属色改名：按机芯档位加价（本款有银色选项时）
            has_silver = any('silver' in (x['name'] or '').lower() for x in p['color_options'])
            sur = (10 if pid.startswith('dm') else 8) if has_silver else 0
        else:
            sur = c.get('sur', 0)         # 金属色之间改名：保持原加价
        changes.append((pid, idx, old, new, img, c.get('sur'), sur))
        c['name'] = new
        c['sur'] = sur

    # 回退：恢复原名原价
    for (pid, idx), sur in REVERT.items():
        c = prods[pid]['color_options'][idx]
        orig = next(t for t in todo_all if t[0] == pid and t[1] == idx)
        changes.append((pid, idx, c['name'], orig[2], c['image'], c.get('sur'), sur))
        c['name'] = orig[2]
        c['sur'] = sur

    # 补充改名（彩色硅胶带等）
    for (pid, idx), (new, sur) in PATCH.items():
        c = prods[pid]['color_options'][idx]
        changes.append((pid, idx, c['name'], new, c['image'], c.get('sur'), sur))
        c['name'] = new
        c['sur'] = sur

    # Silver sur 一律 0
    for p in db['products']:
        for c in (p.get('color_options') or []):
            if 'silver' in (c['name'] or '').lower() and (c.get('sur') or 0) != 0:
                changes.append((p['id'], -1, c['name'], c['name'], c['image'], c.get('sur'), 0))
                c['sur'] = 0

    # 数量修正
    for pid in ('dm-1985', 'dm-2106DG'):
        prods[pid]['colors'] = len(prods[pid]['color_options'])

    # 3010 重建
    p = prods['dm-3010']
    p['color_options'] = [
        {'name': 'Gold', 'image': '/uploads/products/3010-main.jpg', 'sur': 0},
        {'name': 'Two-Tone Gold', 'image': '/uploads/products/3010-c1.jpg', 'sur': 0},
        {'name': 'Gold', 'image': '/uploads/products/3010-c2.jpg', 'sur': 0},
    ]
    p['gallery'] = ['/uploads/products/3010-c1.jpg', '/uploads/products/3010-c2.jpg']
    p['colors'] = 3
    changes.append(('dm-3010', -1, 'Silver/Two-Tone Gold×2', 'Gold/Two-Tone Gold/Gold', '', '-', 0))

    print(f'共 {len(changes)} 处修改，涉及 {len(set(c[0] for c in changes))} 款')
    json.dump(changes, open('/tmp/color-audit/applied.json', 'w'), ensure_ascii=False)

    if apply:
        json.dump(db, open('data/.backup-round9.json', 'w'), ensure_ascii=False, indent=2)
        json.dump(db, open('data/db.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        print('db.json 已写入（备份 data/.backup-round9.json）')
    if push:
        s = requests.Session()
        B = 'https://www.joefoxwatch.com'
        r = s.post(B + '/admin/login', data={'username': 'admin', 'password': 'joefox2026'}, timeout=30)
        print('登录:', r.status_code)
        pids = sorted(set(c[0] for c in changes))
        ok, fail = 0, []
        for pid in pids:
            p = prods[pid]
            sp = p.get('specs') or {}
            fields = {
                'title': p.get('title', ''), 'name': p.get('name', ''), 'model': p.get('model', ''),
                'series': p.get('series', 'dual-movement'), 'category': p.get('category', ''),
                'movement': p.get('movement', ''), 'japanese_option': p.get('japanese_option', ''),
                'gold_option': p.get('gold_option', '') or '', 'moq_mono': p.get('moq_mono', ''),
                'moq_mixed': p.get('moq_mixed', ''), 'colors': str(p.get('colors', 0)),
                'description': p.get('description', ''), 'features': '\n'.join(p.get('features') or []),
                'gallery': '\n'.join(p.get('gallery') or []), 'sort_order': str(p.get('sort_order', 999)),
                'active': 'on',
                'spec_thickness': sp.get('case_thickness', ''), 'spec_diameter': sp.get('case_diameter', ''),
                'spec_band': sp.get('band_width', ''), 'spec_weight': sp.get('weight', ''),
                'spec_crystal': sp.get('crystal', 'Mineral Glass'), 'spec_case': sp.get('case', ''),
                'spec_strap': sp.get('strap', ''),
                'color_options': json.dumps(p.get('color_options', []), ensure_ascii=False),
            }
            for j, t in enumerate((p.get('tiers') or [])[:4]):
                fields[f'tier_qty_{j}'] = str(t.get('qty', ''))
                fields[f'tier_price_{j}'] = str(t.get('price', ''))
            try:
                r = s.post(B + '/admin/products/' + pid, data=fields, timeout=60)
                if r.status_code == 200:
                    ok += 1
                else:
                    fail.append((pid, r.status_code))
            except Exception as e:
                fail.append((pid, str(e)[:50]))
        print(f'同步生产: 成功 {ok}/{len(pids)}, 失败 {fail[:5]}')


if __name__ == '__main__':
    main()
