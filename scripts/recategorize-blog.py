#!/usr/bin/env python3
"""博客分类重整（老板确认方案）。

技术大分类「Materials & Craftsmanship」：表壳表盘材质 / 表带材质 / 表盘制作 / 防水 / 双机芯。
迪拜转口并入 Sourcing & Audit（消除孤立的 Sourcing & Distribution）。
其余保持不变。

注意 server.js /admin/blog/:id 的 active 是硬覆盖（req.body.active === 'on'），
必须带 active=on，否则文章被下架 404。pinned 不传即保留，不影响置顶。
"""
import requests

BASE = 'https://www.joefoxwatch.com'
USER, PASS = 'admin', 'joefox2026'

MCC = 'Materials & Craftsmanship'

# slug -> 新分类
CHANGES = {
    # 归入材料与工艺（技术大分类）
    'watch-case-materials-and-finishes': MCC,                                   # 表壳表盘材质
    'watch-strap-materials-steel-silicone-pu-nylon-buyers-guide': MCC,          # 表带材质
    'how-a-watch-dial-is-made-from-drawing-to-production': MCC,                 # 表盘制作
    'watch-water-resistance-30m-50m-100m-buyers-guide': MCC,                    # 防水
    'analog-digital-dual-movement-watches-guide': MCC,                          # 双机芯
    # 迪拜转口并入采购验厂
    'watch-dubai-reexport': 'Sourcing & Audit',
}

SLUG_TO_ID = {
    'watch-case-materials-and-finishes': 'post-9a5e2e8b',
    'watch-strap-materials-steel-silicone-pu-nylon-buyers-guide': 'post-ddad8adf',
    'watch-dubai-reexport': 'post-0972db28',
    'watch-brand-cost-breakdown': 'post-0b585c8f',
    'how-a-watch-dial-is-made-from-drawing-to-production': 'post-721c2adf',
    'watch-water-resistance-30m-50m-100m-buyers-guide': 'post-021756c3',
    'private-label-oem-odm-watch-manufacturing': 'post-02f3f1eb',
    'oem-watch-manufacturing-process': 'post-ff1e8eca',
    'why-buy-wholesale-watches-from-joefox-factory': 'post-36543bd8',
    'oem-watch-moq-and-lead-time-explained': 'post-d1f44051',
    'analog-digital-dual-movement-watches-guide': 'post-b6c456c5',
    'how-to-choose-a-watch-manufacturer': 'post-d9a57add',
}


def main():
    s = requests.Session()
    s.headers['User-Agent'] = 'joefox-blog-sync/2.0'
    r = s.post(BASE + '/admin/login', data={'username': USER, 'password': PASS}, timeout=60)
    if r.status_code >= 400:
        print('LOGIN FAILED', r.status_code); return
    print('登录 OK')

    for slug, cat in CHANGES.items():
        pid = SLUG_TO_ID[slug]
        r = s.post(BASE + '/admin/blog/' + pid,
                   data={'category': cat, 'active': 'on'},
                   allow_redirects=True, timeout=60)
        ok = r.status_code == 200
        print(('OK  ' if ok else 'FAIL'), '%-60s -> %s' % (slug, cat))


if __name__ == '__main__':
    main()
