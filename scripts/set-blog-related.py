#!/usr/bin/env python3
"""批量设置博客 related 字段（只传 related，其他字段走服务端保留逻辑不覆盖）。"""
import requests

BASE = 'https://www.joefoxwatch.com'
USER, PASS = 'admin', 'joefox2026'

# slug -> 关联的 3 篇 slug（按主题相关性）
RELATED = {
    'watch-strap-materials-steel-silicone-pu-nylon-buyers-guide': [
        'watch-brand-cost-breakdown',
        'analog-digital-dual-movement-watches-guide',
        'oem-watch-moq-and-lead-time-explained',
    ],
    'watch-dubai-reexport': [
        'how-to-choose-a-watch-manufacturer',
        'oem-watch-manufacturing-process',
        'why-buy-wholesale-watches-from-joefox-factory',
    ],
    'watch-brand-cost-breakdown': [
        'oem-watch-moq-and-lead-time-explained',
        'watch-strap-materials-steel-silicone-pu-nylon-buyers-guide',
        'oem-watch-manufacturing-process',
    ],
    'how-a-watch-dial-is-made-from-drawing-to-production': [
        'oem-watch-manufacturing-process',
        'why-buy-wholesale-watches-from-joefox-factory',
        'watch-brand-cost-breakdown',
    ],
    'watch-water-resistance-30m-50m-100m-buyers-guide': [
        'oem-watch-manufacturing-process',
        'how-to-choose-a-watch-manufacturer',
        'watch-strap-materials-steel-silicone-pu-nylon-buyers-guide',
    ],
    'private-label-oem-odm-watch-manufacturing': [
        'oem-watch-manufacturing-process',
        'oem-watch-moq-and-lead-time-explained',
        'how-to-choose-a-watch-manufacturer',
    ],
    'oem-watch-manufacturing-process': [
        'private-label-oem-odm-watch-manufacturing',
        'watch-brand-cost-breakdown',
        'how-a-watch-dial-is-made-from-drawing-to-production',
    ],
    'why-buy-wholesale-watches-from-joefox-factory': [
        'how-to-choose-a-watch-manufacturer',
        'oem-watch-manufacturing-process',
        'how-a-watch-dial-is-made-from-drawing-to-production',
    ],
    'oem-watch-moq-and-lead-time-explained': [
        'watch-brand-cost-breakdown',
        'watch-strap-materials-steel-silicone-pu-nylon-buyers-guide',
        'private-label-oem-odm-watch-manufacturing',
    ],
    'analog-digital-dual-movement-watches-guide': [
        'watch-strap-materials-steel-silicone-pu-nylon-buyers-guide',
        'watch-water-resistance-30m-50m-100m-buyers-guide',
        'oem-watch-moq-and-lead-time-explained',
    ],
    'how-to-choose-a-watch-manufacturer': [
        'why-buy-wholesale-watches-from-joefox-factory',
        'oem-watch-manufacturing-process',
        'private-label-oem-odm-watch-manufacturing',
    ],
}

# slug -> id（线上）
SLUG_TO_ID = {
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

    for slug, rel in RELATED.items():
        pid = SLUG_TO_ID[slug]
        # 注意：必须带 active=on！server.js 的 active 是硬覆盖（req.body.active === 'on'），
        # 不带会把文章下架（404）。title/content 等是 ?? prev 保留，可不传。
        r = s.post(BASE + '/admin/blog/' + pid,
                   data={'related': ','.join(rel), 'active': 'on'},
                   allow_redirects=True, timeout=60)
        ok = r.status_code == 200
        print(('OK  ' if ok else 'FAIL'), slug, '->', ','.join(rel))


if __name__ == '__main__':
    main()
