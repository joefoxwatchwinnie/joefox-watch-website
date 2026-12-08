#!/usr/bin/env python3
"""把首页首屏文案与首页 SEO 同步到生产库（db.json 在持久卷上，部署不会覆盖）。

用法：python3 scripts/sync-hero-2026-11-24.py [--base https://www.joefoxwatch.com]
"""
import argparse
import http.cookiejar
import sys
import urllib.parse
import urllib.request

USER = 'admin'
PWD = 'joefox2026'

HERO = {
    'title_0': 'A house of watches,|built on patience.',
    'subtitle_0': 'JOEFOX · Guangzhou · Since 1990',
    'description_0': ('A watch house in Guangzhou since 1990, and under our own name since 2020. '
                      'Dual-movement sports watches, classic quartz, and a small automatic range — '
                      'sold in more than twenty countries.'),
    'cta_text_0': 'The collection',
    'cta_link_0': '/products',
    'active_0': 'on',
}

SEO = {
    'title_home': 'JOEFOX | A Watch House in Guangzhou Since 1990',
    'desc_home': ('JOEFOX has made its own line of watches in Guangzhou since 1990: 219 references of '
                  'dual-movement sports, classic quartz and automatic watches, supplied to importers '
                  'and retailers in more than twenty countries.'),
}


def build_opener():
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def post(opener, url, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers={
        'Content-Type': 'application/x-www-form-urlencoded',
        'User-Agent': 'joefox-sync/1.0',
    })
    with opener.open(req, timeout=60) as r:
        return r.status, r.geturl()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://www.joefoxwatch.com')
    args = ap.parse_args()
    base = args.base.rstrip('/')

    op = build_opener()
    st, url = post(op, base + '/admin/login', {'username': USER, 'password': PWD})
    if '/admin/login' in url:
        print('登录失败，密码或用户名不对')
        return 1
    print('登录成功', st, url)

    st, url = post(op, base + '/admin/banners', HERO)
    print('banner 已更新', st, url)

    st, url = post(op, base + '/admin/pages', SEO)
    print('SEO 已更新', st, url)
    return 0


if __name__ == '__main__':
    sys.exit(main())
