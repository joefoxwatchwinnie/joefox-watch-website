#!/usr/bin/env python3
"""按 PDF 目录重建全部 74 款双机芯产品的颜色与图片。--apply 才写库。"""
import json, os, shutil, sys

OUT = '/tmp/pdf-colors'
report = json.load(open(f'{OUT}/report.json'))
final = json.load(open(f'{OUT}/final-names.json'))
notes = json.load(open(f'{OUT}/notes.json'))

# 人工目检修正（大字号蒙太奇 big5-big15）
CORR = {
 ('2809',6):'Green',
 ('1976',3):'Blue',
 ('1971B',3):'Blue',('1971B',6):'Two-Tone Gold',('1971B',8):'Gold',('1971B',9):'Gold',
 ('2309',4):'Blue',('2309',5):'Gold',('2309',7):'Gold',
 ('1962',3):'Blue',('1962',6):'Gold',('1962',7):'Gold',
 ('1946',4):'Gold',
 ('1868',4):'Blue',('1868',8):'Gold',
 ('2555',2):'Blue',('2555',3):'Green',('2555',4):'Red',('2555',5):'Blue',('2555',7):'Gold',('2555',8):'Gold',
 ('2511',2):'Blue',('2511',4):'Green',('2511',5):'Gold',('2511',6):'Gold',('2511',7):'Gold',
 ('1982',4):'Blue',('1982',6):'Brown',('1982',7):'Black',
 ('2309B',3):'Blue',('2309B',4):'Black',('2309B',7):'Gold',
 ('1945',3):'Blue',('1945',5):'Gold',('1945',7):'Gold',('1945',8):'Gold',
 ('2533',5):'Gold',('2533',6):'Two-Tone Gold',('2533',7):'Gold',
 ('1514',1):'Silver',('1514',2):'Silver',('1514',3):'Silver',('1514',4):'Silver',('1514',5):'Black',
 ('1514',6):'Two-Tone Gold',('1514',7):'Gold',('1514',8):'Gold',('1514',9):'Blue',('1514',10):'Blue',
 ('1730',5):'Two-Tone Gold',('1730',6):'Gold',('1730',8):'Gold',
 ('1941',5):'Gold',
 ('1943C',1):'Blue',('1943C',7):'Gold',
 ('1948',8):'Two-Tone Gold',('1948',9):'Gold',('1948',10):'Two-Tone Gold',
 ('1948B',3):'Blue',('1948B',7):'Two-Tone Gold',('1948B',8):'Gold',
 ('1948H',8):'Gold',
 ('1951',7):'Gold',
 ('1952',6):'Gold',
 ('1965',5):'Black',
 ('1967',4):'Red',('1967',5):'Yellow',('1967',7):'Gold',
 ('1971',8):'Gold',('1971',9):'Gold',('1971',10):'Black',
 ('1972',5):'Black',('1972',7):'Gold',
 ('1978',7):'Two-Tone Gold',('1978',8):'Gold',
 ('1985',4):'Black',('1985',7):'Gold',('1985',8):'Gold',
 ('1989C',6):'Gold',('1989C',9):'Gold',('1989C',10):'Gold',
 ('2019C',6):'Gold',('2019C',7):'Gold',
 ('2310',8):'Gold',('2310',9):'Two-Tone Gold',
 ('1934D',3):'Red',('1934D',4):'Orange',('1934D',6):'Yellow',
 ('1523B',5):'Blue',('1523B',8):'Orange',('1523B',9):'Red',
}
FULL = {  # 整组重命名（原 split-composite / 全 Other 款）
 '3010': ['Silver','Black','Blue','Red','Green','Two-Tone Gold','Two-Tone Gold','Gold','Gold','Gold'],
 '2420': ['Black','Blue','Gold','Silver','Grey','Blue','Gold','Rose Gold','Gold','Silver'],
 '3028': ['Silver','Silver','Blue','Black','Two-Tone Gold','Two-Tone Gold','Blue','Blue','Gold'],
 '1942': ['Black','Silver','Silver','Two-Tone Gold','Two-Tone Gold','Two-Tone Gold','Blue','Gold'],
 '1943B': ['Silver','Black','Blue','Two-Tone Gold','Two-Tone Gold','Gold','Black'],
 '1956': ['Silver','Silver','Blue','Two-Tone Gold','Two-Tone Gold','Gold','Black'],
 '2106B': ['Silver','Black','Blue','Gold','Silver','Blue'],
 '2106C': ['Black','Blue','Silver','Gold','Blue'],
 '2106DG': ['Silver','Black','Blue','Gold','Silver','Blue'],
 '2106E': ['Silver','Blue','Two-Tone Gold','Two-Tone Gold','Two-Tone Gold','Blue','Gold','Black'],
 '2106F': ['Silver','Two-Tone Gold','Silver','Two-Tone Gold','Two-Tone Gold','Blue','Gold','Black'],
 '2106': ['Silver','Silver','Blue','Gold','Blue','Black'],
 '2106H': ['Silver','Silver','Blue','Blue','Two-Tone Gold','Blue','Gold'],
 '1960': ['Black','Black','Black','Silver','Blue','Gold','Silver','Two-Tone Gold','Gold','Gold'],
 '2311': ['Black','Silver','Blue','Black','Black','Blue','Silver','Two-Tone Gold','Two-Tone Gold','Gold','Gold','Two-Tone Gold'],
 '24007': ['Black','Brown','Green','White','Orange','Blue','White','Pink','Green','Blue','Brown','Green','Black','Black'],
}
for m, names in FULL.items():
    final[m] = names
for (m, i), v in CORR.items():
    if m in final and 1 <= i <= len(final[m]):
        final[m][i-1] = v
    else:
        print('WARN corr skipped', m, i)

GOLD_FAMILY = {'Gold', 'Two-Tone Gold', 'Rose Gold', 'Two-Tone Rose Gold'}
def sur_for(model, name):
    note = notes.get(model) or {}
    if not note.get('sur_note'):
        return 0
    txt = note['sur_note']
    amt = int(note['sur_amt'])
    has = lambda kw: kw in txt
    if name == 'Silver': return 0
    if name in GOLD_FAMILY: return amt if has('Gold') else 0
    if name == 'Blue': return amt if has('Blue') else 0
    if name == 'Black': return amt if has('Black') else 0
    return 0  # Red/Green/White/Pink 等盘色不加价

apply = '--apply' in sys.argv
db = json.load(open('data/db.json'))
pmap = {}
for p in db['products']:
    if p['id'].startswith('dm-'):
        pmap[p['id'][3:].upper()] = p

n_colors = 0; n_models = 0; changes = []
for r in report:
    model = r['model']
    p = pmap.get(model.upper())
    if not p:
        print('WARN no product for', model); continue
    names = final[model]
    assert len(names) == r['found'], (model, len(names), r['found'])
    old = [(c['name'], c.get('sur')) for c in (p.get('color_options') or [])]
    opts = []
    for i, name in enumerate(names, 1):
        src = f'{OUT}/{model}-t{i:02d}.jpg'
        dst = f'public/uploads/products/{model}-c{i:02d}.jpg'
        if apply:
            shutil.copyfile(src, dst)
        opts.append({'image': f'/uploads/products/{model}-c{i:02d}.jpg', 'name': name, 'sur': sur_for(model, name)})
    # 1523B 保留用户后加的 3 个自定义色 (c10 米 / c11 绿 / c12 黑)
    if model == '1523B':
        keep = [c for c in (p.get('color_options') or [])[9:12]]
        if len(keep) == 3:
            opts += keep
        main_img = '/uploads/products/1523B-c12.jpg'  # 用户要求黑色当主图
    else:
        main_img = opts[0]['image']
    if apply:
        p['color_options'] = opts
        p['colors'] = len(opts)
        p['image'] = main_img
        p['gallery'] = [c['image'] for c in opts]
    n_models += 1; n_colors += len(opts)
    changes.append((model, len(old), len(opts)))

print(f'模型 {n_models}，色数合计 {n_colors}')
for m, a, b in changes:
    if a != b: print('  数量变化', m, a, '->', b)
if apply:
    shutil.copyfile('data/db.json', 'scripts/.backup-db-before-round10.json')
    json.dump(db, open('data/db.json', 'w'), ensure_ascii=False, indent=2)
    print('已写入 data/db.json（备份 scripts/.backup-db-before-round10.json）')
else:
    print('DRY-RUN：未写库')
