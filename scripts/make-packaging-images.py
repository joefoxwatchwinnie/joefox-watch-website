#!/usr/bin/env python3
"""盒子选项目录图：白底 600x600，跟代码一起部署（public/img/packaging）"""

import os
import numpy as np
from PIL import Image

SRC = '/Users/cc/.workbuddy/clipboard-images/'
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   'public', 'img', 'packaging')

# key -> (文件名, 预裁比例框或 None)
JOBS = {
    'square':      ('clipboard-2026-11-17T09-22-06-269Z-e7e83b26.jpg', None, 0.07),
    'round-small': ('clipboard-2026-11-17T09-22-06-271Z-73ccd7bb.jpg', None, 0.07),
    # 这张桶身正面印着别家品牌，只留桶口/内衬/盖子那一段，完全避开印刷
    'round-large': ('clipboard-2026-11-17T09-22-06-273Z-af2abad2.jpg', (.03, .08, .78, .49), 0.01),
}


def subject_square(im, size=600, pad=0.10, thr=246):
    im = im.convert('RGB')
    a = np.asarray(im.convert('L'))
    ys, xs = np.where(a < thr)
    if not len(xs):
        x0, y0, x1, y1 = 0, 0, im.size[0], im.size[1]
    else:
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    side = int(max(x1 - x0, y1 - y0) * (1 + pad * 2))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    left, top = cx - side // 2, cy - side // 2
    canvas = Image.new('RGB', (side, side), (255, 255, 255))
    # 只贴图内那部分：crop 越界时 PIL 会用黑填充，直接整块 paste 会出现黑边
    box = (max(0, left), max(0, top), min(im.size[0], left + side), min(im.size[1], top + side))
    canvas.paste(im.crop(box), (box[0] - left, box[1] - top))
    return canvas.resize((size, size), Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    for key, (name, box, pad) in JOBS.items():
        im = Image.open(SRC + name).convert('RGB')
        if box:
            w, h = im.size
            im = im.crop((int(w * box[0]), int(h * box[1]), int(w * box[2]), int(h * box[3])))
        out = subject_square(im, pad=pad)
        path = os.path.join(OUT, key + '.jpg')
        out.save(path, 'JPEG', quality=86, optimize=True, progressive=True)
        print('%-12s %s  %.0f KB' % (key, out.size, os.path.getsize(path) / 1024))


if __name__ == '__main__':
    main()
