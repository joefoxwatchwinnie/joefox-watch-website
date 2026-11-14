#!/usr/bin/env python3
"""清理石英款白底图里"别的表"的残留碎片。

两次踩坑记录（改这个文件前先读）：

  1) 按"外接框之外才涂白"——残留物常常落在主体外接框之内（表冠旁一条金色
     细边、9 点位置一小块表耳），清不掉。
  2) 按"面积小于主体 2% 就涂白"+"腐蚀断细连接"——石英款里有大量多角度
     合成图，表带是一节一节的、节间白缝只有 2~3px，每节单独成块且面积很小，
     会被整条表带削掉（实测误删 1089 张，已回滚）。

现在这条判定只看"离主体有多远"，不看面积阈值：
  主体块   = 面积 >= 主体最大值 2% 的连通域
  近邻区   = 主体块向外膨胀 NEAR 像素
  删除条件 = 该块面积 < 主体 0.5%  且  80% 以上像素落在近邻区之外

表节距主体 2~3px → 落在近邻区内 → 保留；
页面上真正属于"另一只表"的碎屑通常离主体 10px 以上 → 删除。
仍与主体直接相连的尖刺（例如 12056 表冠右侧那条）需要单独手工处理。

  --dry-run  只统计，不写文件（默认）
  --apply    写回原文件（先备份到 data/backup-quartz-before-clean）
  --report   把删除量最大的若干张导出到 /tmp/quartz-clean-report 供抽查
"""
import glob
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

IMGDIR = 'public/uploads/quartz'
BACKUP = 'data/backup-quartz-before-clean'
BAND_THRESHOLD = 242      # 判定为白底的边缘亮度
MIN_EDGE_WHITE = 0.85     # 边缘纯白比例达到这个值才算白底图
MASK_LEVEL = 18           # 非白像素判定阈值
BIG_RATIO = 0.02          # 面积 >= 主体 2% 视为"主体块"
SMALL_RATIO = 0.005       # 面积 < 主体 0.5% 才有资格被判为碎片
NEAR = 8                  # 近邻半径（像素）
OUTSIDE_RATIO = 0.95      # 碎片需有 95% 以上像素在近邻区外


def is_white_bg(arr):
    h, w, _ = arr.shape
    band = max(4, int(min(h, w) * 0.03))
    edges = np.concatenate([
        arr[:band].reshape(-1, 3),
        arr[-band:].reshape(-1, 3),
        arr[:, :band].reshape(-1, 3),
        arr[:, -band:].reshape(-1, 3),
    ])
    return float(((edges > BAND_THRESHOLD).all(axis=1)).mean()) > MIN_EDGE_WHITE


def analyse(path):
    """返回 (统计信息, 清理后的数组或 None)。"""
    im = Image.open(path).convert('RGB')
    arr = np.asarray(im).astype(np.int16)
    if not is_white_bg(arr):
        return None, None
    mask = (255 - arr.min(axis=2)) > MASK_LEVEL
    if not mask.any():
        return None, None

    lab, n = ndimage.label(mask)
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    total = float(sizes.max())

    big_mask = np.zeros_like(mask)
    big_labels = [k for k in range(1, n + 1) if sizes[k - 1] >= total * BIG_RATIO]
    # 多角度合成图（三只表并排 / 表 + 规格条）是设计稿，本身不存在"另一只表露出来"
    # 的残片，清理只会误伤表盘刻度，按第二块是否接近最大块来识别并跳过。
    if len(big_labels) >= 2:
        ranked = sorted((sizes[k - 1] for k in big_labels), reverse=True)
        if ranked[1] >= ranked[0] * 0.5:
            return {'removed': 0, 'components': int(n), 'dropped': 0, 'ratio': 0.0, 'skipped': True}, None
    for k in big_labels:
        big_mask |= (lab == k)
    # 表盘通常是很浅的银色，接近白色会被判成背景，于是表盘上的刻度数字/文字
    # 变成一堆孤立小块。把每个主体块围住的内部区域分别填实，用于保护这些印刷
    # 元素（逐块填而不是合并后填，避免多角度合成图里块间空隙被误当成洞）。
    solid = np.zeros_like(mask)
    for k in big_labels:
        solid |= ndimage.binary_fill_holes(ndimage.binary_closing(lab == k, iterations=3))
    near = ndimage.binary_dilation(big_mask, iterations=NEAR) | solid

    keep = big_mask.copy()
    dropped = 0
    for k in range(1, n + 1):
        if sizes[k - 1] >= total * BIG_RATIO:
            continue
        block = (lab == k)
        bsz = float(sizes[k - 1])
        if bsz >= total * SMALL_RATIO:
            keep |= block
            continue
        outside = float((block & ~near).sum()) / max(1.0, bsz)
        if outside >= OUTSIDE_RATIO:
            dropped += 1
        else:
            keep |= block

    removed = mask & ~keep
    nremoved = int(removed.sum())
    out = None
    if nremoved:
        out = arr.copy()
        out[removed] = [255, 255, 255]
    stats = {
        'removed': nremoved,
        'components': int(n),
        'dropped': dropped,
        'ratio': nremoved / max(1.0, float(mask.sum())),
    }
    del arr, mask, lab, keep, removed, big_mask, near
    return stats, out


def worker(job):
    path, do_write = job
    stats, out = analyse(path)
    if stats is None:
        return {'path': path, 'white': False}
    if do_write and out is not None:
        os.makedirs(BACKUP, exist_ok=True)
        bak = os.path.join(BACKUP, os.path.basename(path))
        if not os.path.exists(bak):
            Image.open(path).save(bak, quality=95)
        Image.fromarray(out.astype(np.uint8)).save(path, quality=92, optimize=True)
    return {'path': path, 'white': True, **stats}


def main():
    apply_now = '--apply' in sys.argv
    report = '--report' in sys.argv
    files = sorted(glob.glob(IMGDIR + '/*.jpg'))
    jobs = [(f, apply_now) for f in files]

    with Pool(6) as pool:
        results = pool.map(worker, jobs, chunksize=8)

    white = [r for r in results if r.get('white')]
    touched = [r for r in white if r['removed'] > 0]
    print('图片总数 %d | 白底 %d | 场景图跳过 %d | 需要清理 %d'
          % (len(files), len(white), len(files) - len(white), len(touched)))
    if touched:
        ratios = [r['ratio'] for r in touched]
        print('删除像素占非白像素：中位 %.3f%%  最大 %.3f%%'
              % (float(np.median(ratios)) * 100, max(ratios) * 100))
        touched.sort(key=lambda r: -r['removed'])
        print('删除最多的 8 张：')
        for r in touched[:8]:
            print('  %-30s 删除 %6d px  连接块 %3d 个（去掉 %d）'
                  % (os.path.basename(r['path']), r['removed'], r['components'], r['dropped']))

    if report:
        outdir = '/tmp/quartz-clean-report'
        os.makedirs(outdir, exist_ok=True)
        for r in touched[:10]:
            _, out = analyse(r['path'])
            if out is not None:
                Image.fromarray(out.astype(np.uint8)).save(
                    os.path.join(outdir, os.path.basename(r['path']).replace('.jpg', '.png')))
        print('抽查图已写入 ' + outdir)

    if apply_now:
        print('已写回 %d 张，原始备份在 %s' % (len(touched), BACKUP))
    else:
        print('（未写入。确认后加 --apply）')


if __name__ == '__main__':
    main()
