# -*- coding: utf-8 -*-
"""把石英系列配色图整理成"一张图一只表"的白底 3:4 图。

问题：工厂图常是「一只正面表 + 一只侧视切片」或「两色并排」，底部还压一条浅灰
地平线。页面上色块一多，看起来就是"图很乱"。

做法（只裁剪 + 去线，不动表体）：
  1. 缩小到 1/2 灰度分析：整行整列几乎全是浅灰(120~246) → 判为地平线，涂白
  2. 连通域取最大的一块，且宽高比 ≥0.42、高 ≥0.6 画面高（= 完整正面表）
  3. 把这块裁出来，等比缩到 1200x1600 白底画布，居中，四周留 5%
  4. 找不到完整表（半只表/空图）→ 跳过并记录，需人工补图

用法：
  python3 scripts/normalize-quartz-shots.py                    # 报告模式（只输出统计）
  python3 scripts/normalize-quartz-shots.py --apply            # 覆盖原图（先备份）
  python3 scripts/normalize-quartz-shots.py --apply --only qz-12092
"""
import json, os, sys, shutil, datetime
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
W_OUT, H_OUT = 1200, 1600
PAD = 0.05
SCALE = 0.5
WHITE = 246

apply_mode = '--apply' in sys.argv
only = None
if '--only' in sys.argv:
    i = sys.argv.index('--only')
    if i + 1 < len(sys.argv):
        only = sys.argv[i + 1]


def analyse(img):
    """返回 (cells, line_rows, line_cols)，cells 坐标已还原到原图。"""
    g = img.convert('L')
    sw, sh = max(1, int(g.width * SCALE)), max(1, int(g.height * SCALE))
    a = np.asarray(g.resize((sw, sh), Image.BILINEAR))
    H, W = a.shape
    mask = a < WHITE
    soft = (a >= 120) & (a <= WHITE)
    # 只认横向地平线：整行 ≥85% 是浅灰，且这一带很薄（≤6px@半分辨率）。
    # 竖线不处理，银色表带的竖直高光会被误判。
    cand = np.where(soft.sum(1) > 0.85 * W)[0]
    line_rows = []
    if len(cand):
        for run in np.split(cand, np.where(np.diff(cand) > 1)[0] + 1):
            if len(run) <= 6:
                line_rows.extend(run.tolist())
    line_rows = np.array(line_rows, dtype=int)
    line_cols = np.array([], dtype=int)
    for r in line_rows:
        mask[r, :] = False
    for c in line_cols:
        mask[:, c] = False
    lab, n = ndimage.label(mask)
    cells = []
    if n:
        objs = ndimage.find_objects(lab)
        sizes = ndimage.sum(mask, lab, range(1, n + 1))
        for sl, sz in zip(objs, sizes):
            if sz < mask.size * 0.002:
                continue
            ys, xs = sl
            cells.append({'box': (xs.start / SCALE, ys.start / SCALE, xs.stop / SCALE, ys.stop / SCALE),
                          'area': int(sz),
                          'h': (ys.stop - ys.start) / H,
                          'w': (xs.stop - xs.start) / W})
        cells = merge_cells(cells, W, H)
        cells.sort(key=lambda c: -c['area'])
    return cells, line_rows / SCALE, line_cols / SCALE


def merge_cells(cells, W, H):
    """银色表的表带与表壳常被切成几块，按"纵向重叠 + 横向紧邻"合并成一只表。
    两只并排的表之间有明显白缝（≥5% 宽），不会被粘在一起。"""
    cells = sorted(cells, key=lambda c: c['box'][0])
    merged = True
    while merged:
        merged = False
        for i in range(len(cells)):
            for j in range(i + 1, len(cells)):
                a, b = cells[i], cells[j]
                ax0, ay0, ax1, ay1 = a['box']
                bx0, by0, bx1, by1 = b['box']
                ov = min(ay1, by1) - max(ay0, by0)
                minh = min(ay1 - ay0, by1 - by0)
                gap = max(bx0 - ax1, ax0 - bx1, 0)
                if minh > 0 and ov / minh > 0.5 and gap <= 0.03 * W:
                    x0, y0 = min(ax0, bx0), min(ay0, by0)
                    x1, y1 = max(ax1, bx1), max(ay1, by1)
                    cells[i] = {'box': (x0, y0, x1, y1), 'area': a['area'] + b['area'],
                                'h': (y1 - y0) / H, 'w': (x1 - x0) / W}
                    cells.pop(j)
                    merged = True
                    break
            if merged:
                break
    return cells


def is_full(c):
    """完整的一只表：够高、够宽，宽高比在合理区间（过窄=半只/侧视，过宽=两只粘一起）。"""
    if c['h'] < 0.60 or c['w'] < 0.15:
        return False
    ar = c['w'] / max(c['h'], 1e-6)
    return 0.42 <= ar <= 0.95


def clean_image(img, line_rows, line_cols):
    """把地平线像素涂白（只涂浅灰像素，避免伤到深色表体）。"""
    a = np.array(img)
    gray = a.mean(-1)
    for r in line_rows:
        y0, y1 = int(r), int(r) + 2
        band = gray[y0:y1, :]
        sel = (band >= 120) & (band <= WHITE)
        a[y0:y1, :][sel] = 255
    for c in line_cols:
        x0, x1 = int(c), int(c) + 2
        band = gray[:, x0:x1]
        sel = (band >= 120) & (band <= WHITE)
        a[:, x0:x1][sel] = 255
    return Image.fromarray(a)


def normalize(path, out_path):
    img = Image.open(path).convert('RGB')
    cells, lr, lc = analyse(img)
    if not cells:
        return 'empty', 0
    full = [c for c in cells if is_full(c)]
    if not full:
        return 'partial', len(cells)
    best = full[0]
    work = clean_image(img, lr, lc) if (len(lr) or len(lc)) else img
    x0, y0, x1, y1 = [int(v) for v in best['box']]
    m = 4
    crop = work.crop((max(0, x0 - m), max(0, y0 - m), min(work.width, x1 + m), min(work.height, y1 + m)))
    max_w, max_h = W_OUT * (1 - 2 * PAD), H_OUT * (1 - 2 * PAD)
    s = min(max_w / crop.width, max_h / crop.height, 1.0)   # 只缩不放，保持整套图的比例一致
    crop = crop.resize((max(1, int(crop.width * s)), max(1, int(crop.height * s))), Image.LANCZOS)
    canvas = Image.new('RGB', (W_OUT, H_OUT), 'white')
    canvas.paste(crop, ((W_OUT - crop.width) // 2, (H_OUT - crop.height) // 2))
    canvas.save(out_path, quality=92, optimize=True, progressive=True)
    return 'ok', len(cells)


db = json.load(open('data/db.json'))
targets = []
for p in db['products']:
    if p.get('series') != 'quartz':
        continue
    if only and p['id'] != only:
        continue
    for co in p.get('color_options') or []:
        rel = co['image'].lstrip('/')
        f = os.path.join('public', rel)
        if os.path.exists(f):
            targets.append((p['id'], co.get('label') or co.get('name'), rel, f))

stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
backup = os.path.join('data', 'backup-quartz-norm-' + stamp)
report, skipped = [], []

for ti, (pid, label, rel, f) in enumerate(targets, 1):
    if ti % 200 == 0:
        print('  ...%d/%d' % (ti, len(targets)), flush=True)
    img = Image.open(f).convert('RGB')
    cs, lr, lc = analyse(img)
    if not cs:
        skipped.append((pid, label, rel, 'empty'))
        continue
    full = [c for c in cs if is_full(c)]
    if not full:
        skipped.append((pid, label, rel, 'partial'))
        continue
    # 图上有第二块前景（第二只表 / 侧视切片 / 地平线）才动手，干净单表一律不动
    if len(cs) < 2 and not len(lr) and not len(lc):
        continue
    if apply_mode:
        os.makedirs(backup, exist_ok=True)
        dst = os.path.join(backup, os.path.basename(rel))
        if not os.path.exists(dst):
            shutil.copy2(f, dst)
        kind, n = normalize(f, f)
        report.append((pid, label, rel, kind, n))
    else:
        report.append((pid, label, rel, 'would-fix', len(cs)))

print('%s %d 张，跳过 %d 张，涉及款式 %d' % ('已处理' if apply_mode else '待处理', len(report), len(skipped), len({r[0] for r in report})))
for r in report[:8]:
    print('  ', r)
if skipped:
    print('需要补图（半只表/空图）:')
    for r in skipped:
        print('  ', r)
if apply_mode:
    print('原图备份:', backup)
json.dump({'fixed': report, 'skipped': skipped}, open('/tmp/norm-report.json', 'w'), ensure_ascii=False)
