# -*- coding: utf-8 -*-
"""按「表带材质 + 钢带颜色」重建颜色选项：色块颜色、加价、排序、带型备注。

规则:
  - 钢带款: 加价只看钢带颜色; 银色 0, 蓝色 0(蓝壳按银带价), 黑/玫金/间金/金色 = X
  - 硅胶/PU/尼龙带款: 全部统一价, 加价 0
用法: python3 apply-color-model.py [--apply]
"""
import json, os, sys, collections
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
AN = json.load(open('/tmp/color-analysis.json'))
# 石英系列另行分析（图在 /uploads/quartz/ 下）
try:
    AN.update(json.load(open('/tmp/color-analysis-quartz.json')))
except FileNotFoundError:
    print('警告: 缺少 /tmp/color-analysis-quartz.json，石英系列颜色不会更新')

BAND_OVERRIDE = {'2636': 'silicone'}
STEEL_LABEL = {
    'silver': 'Silver Steel', 'black': 'Black Steel', 'blue': 'Blue Steel',
    'rose-gold': 'Rose Gold Steel', 'two-tone-gold': 'Two-Tone Gold Steel',
    'gold': 'Gold Steel', 'grey': 'Grey Steel',
}
FACE_LABEL = {
    'black': 'Black', 'silver': 'Silver', 'white': 'White', 'blue': 'Blue',
    'red': 'Red', 'green': 'Green', 'gold': 'Gold', 'rose-gold': 'Rose Gold',
    'two-tone-gold': 'Two-Tone', 'grey': 'Grey', 'other': 'Standard',
}
ORDER = {'silver': 0, 'black': 1, 'blue': 2, 'rose-gold': 3, 'two-tone-gold': 4, 'gold': 5}
# 蓝色钢带同样要电镀，按本款 band_sur 收；只有银/灰钢带免加价
STEEL_SUR = {'silver': 0, 'grey': 0}


def band_of(p):
    m = str(p.get('model', '')).strip()
    if m in BAND_OVERRIDE:
        return BAND_OVERRIDE[m]
    st = ((p.get('specs') or {}).get('strap') or '').lower()
    if 'silicone' in st:
        return 'silicone'
    if 'nylon' in st:
        return 'nylon'
    if 'pu' in st or 'leather' in st:
        return 'pu'
    return 'steel'


def money_sur(p, band):
    if band != 'steel':
        return 0
    if p.get('band_sur') is not None:      # 已算过就沿用，避免多次运行把加价洗成 0
        return p['band_sur']
    surs = [co.get('sur') or 0 for co in p.get('color_options') or []]
    nz = [s for s in surs if s]
    if not nz:
        return 0
    return max(set(nz), key=nz.count)


def hexw(rgb):
    return '#%02X%02X%02X' % tuple(int(max(0, min(255, x))) for x in rgb)


def lbl(bucket):
    return FACE_LABEL.get(bucket, str(bucket).replace('-', ' ').title())


def enrich(p):
    band = band_of(p)
    X = money_sur(p, band)
    opts = []
    for co in p.get('color_options') or []:
        name = (co.get('image') or '').split('/')[-1]
        a = AN.get(name) or {}
        strap = a.get('strap') or {}
        dial = a.get('dial') or {}
        case = a.get('case') or {}
        bc = strap.get('bucket', 'other')
        o = dict(co)
        o['band'] = band
        o['bc'] = bc
        o['face'] = dial.get('bucket', 'other')
        o['accent'] = a.get('accent_bucket', 'other')
        o['hex2'] = a.get('accent', strap.get('hex', '#CCCCCC'))
        if band == 'steel':
            o['hex'] = strap.get('hex', '#CCCCCC')
            o['sur'] = STEEL_SUR.get(bc, X)
            o['_label'] = lbl(bc) if bc != 'other' else lbl(o['face'])
        else:
            hex_band = strap.get('hex', '#CCCCCC')
            cb = case.get('bucket', 'other')
            # 软带款：带子多为黑白，色块改取表壳颜色才看得出差别
            if cb not in ('other', 'black') or bc in ('silver', 'white'):
                o['hex'] = case.get('hex', hex_band)
            else:
                o['hex'] = '#F0F0F0' if bc in ('silver', 'white') and hex_band.upper() > '#DDDDDD' else hex_band
            o['sur'] = 0
            o['_label'] = (lbl(cb) + ' / ' + lbl(bc)) if cb != bc else lbl(bc)
        opts.append(o)

    if band == 'steel':
        opts.sort(key=lambda o: (ORDER.get(o['bc'], 6),))
    # 重名消歧：先补表盘色，再补强调色，最后加序号；已含该词的就不重复拼
    def with_suffix(base, bucket):
        if not bucket or bucket == 'other':
            return base
        s = lbl(bucket)
        return base if s.lower() in base.lower() else base + ' · ' + s

    groups = {}
    for o in opts:
        groups.setdefault(o['_label'], []).append(o)
    for base, lst in groups.items():
        if len(lst) == 1:
            lst[0]['label'] = base
            continue
        for o in lst:
            o['label'] = with_suffix(base, o['face'])
        if len({o['label'] for o in lst}) == len(lst):
            continue
        for o in lst:
            o['label'] = with_suffix(base, o['accent'])
        if len({o['label'] for o in lst}) == len(lst):
            continue
        # 仍有重名：保留已有后缀，只给重复项编号
        seen = {}
        for o in lst:
            b = o['label']
            seen[b] = seen.get(b, 0) + 1
            if seen[b] > 1:
                o['label'] = '%s (%d)' % (b, seen[b])
    for o in opts:
        o.pop('_label', None)
    p['color_options'] = opts
    p['colors'] = len(opts)
    p['band_type'] = band
    p['band_sur'] = X
    p['band_note'] = {
        'steel': 'Stainless steel bracelet',
        'silicone': 'Silicone strap',
        'pu': 'PU / resin strap',
        'nylon': 'Nylon strap',
    }[band]
    return p


if __name__ == '__main__':
    apply = '--apply' in sys.argv
    db = json.load(open('data/db.json'))
    changed = 0
    stat = collections.Counter()
    for p in db['products']:
        if not p.get('color_options'):
            p['band_type'] = band_of(p)
            continue
        before = json.dumps(p.get('color_options'), ensure_ascii=False, sort_keys=True)
        enrich(p)
        after = json.dumps(p.get('color_options'), ensure_ascii=False, sort_keys=True)
        if before != after:
            changed += 1
        stat[(p['band_type'], p.get('band_sur'))] += 1
    print('产品数', len(db['products']), '颜色数据变更', changed)
    for k, v in sorted(stat.items()):
        print('  band=%-9s sur=%-3s -> %d 款' % (k[0], k[1], v))
    # 抽样展示
    for pid in ['dm-3010', 'dm-2420', 'dm-1514']:
        p = [x for x in db['products'] if x['id'] == pid][0]
        print('==', p['model'], p['band_type'], 'X=', p['band_sur'])
        for o in p['color_options']:
            print('   %-18s %-8s sur=%-3s hex=%s' % (o['label'], o['bc'], o['sur'], o['hex']))
    if apply:
        json.dump(db, open('data/db.json', 'w'), ensure_ascii=False, indent=1)
        print('已写入 data/db.json')
