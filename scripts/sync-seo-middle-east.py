# -*- coding: utf-8 -*-
"""站内中东地域关键词校准：更新各页面 SEO title/meta description。

做法：
  1. /admin/login
  2. POST /admin/pages（title_<key> / desc_<key>）
  3. GET 各页校验

原则：
  - title 尽量保留老板定稿的品牌调性，只精准微调
  - meta_description 加入中东地域词 + 迪拜档口背书
  - 修 oem 页「20-30 days」旧口径 ->「40-50 days」
  - 补 blog 页 title/desc（此前接口漏了 blog key）

用法：
  python3 scripts/sync-seo-middle-east.py                    # 同步到生产
  python3 scripts/sync-seo-middle-east.py --base http://127.0.0.1:3124
"""
import argparse
import sys
import requests

USER, PASS = 'admin', 'joefox2026'

# key -> (title, meta_description)
PAGES = {
    'home': (
        'JOEFOX Watch Manufacturer | Wholesale & OEM Watches Since 1990',
        'JOEFOX is a China-based watch manufacturer with a Dubai showroom and local stock. '
        'Wholesale quartz and dual-movement watches, OEM/ODM manufacturing for importers and '
        'distributors in Saudi Arabia, the UAE and across the GCC. Inspect in person in Dubai or '
        'at our Guangzhou factory.'
    ),
    'products': (
        'Watch Catalog | Wholesale & OEM - JOEFOX',
        'Browse the JOEFOX wholesale watch catalog: dual-movement sport watches and classic quartz '
        'watches for buyers in Saudi Arabia, Dubai and the GCC. MOQ from 100 pcs, tier FOB pricing, '
        'OEM/ODM service and a Dubai showroom with local stock.'
    ),
    'dual': (
        'Dual-Movement Watches Wholesale | JOEFOX B2B Catalog',
        'Wholesale analog-digital dual-movement watches for the Middle East market. FOB tier prices '
        'from 100 pcs, OEM/ODM and private label supported. Dubai showroom with local stock and GCC '
        're-export for Saudi Arabia, UAE and Qatar buyers.'
    ),
    'quartz': (
        'Quartz Watches Wholesale | JOEFOX B2B Catalog',
        'Wholesale quartz watches for distributors and retailers across Saudi Arabia, Dubai and the '
        'GCC. Japanese movement, IP68 waterproof, OEM/ODM supported, with a Dubai showroom and local '
        'stock for fast re-export.'
    ),
    'factory': (
        'Our Factory | JOEFOX Watch Manufacturer in China & Dubai',
        'Watch manufacturing since 1990. Explore the JOEFOX Guangzhou factory and our Dubai showroom '
        'with local stock. Production capacity, quality control and factory audits for importers in '
        'Saudi Arabia, the UAE and the wider GCC.'
    ),
    'oem': (
        'OEM & ODM Service | Custom Watch Manufacturing - JOEFOX',
        'Private label watch manufacturing for the Middle East: custom dial, logo engraving, MOQ '
        '100-300 pcs, sampling 15-20 days and 40-50 days mass production lead time. Dubai showroom '
        'for sample inspection before bulk orders to Saudi Arabia and the GCC.'
    ),
    'sample': (
        'Request a Sample | JOEFOX Watch Factory',
        'Request watch samples from JOEFOX. Fast 15-20 day sampling for wholesale, OEM and private '
        'label projects, with a Dubai showroom where GCC buyers can inspect stock in person before '
        'placing bulk orders.'
    ),
    'contact': (
        'Contact Us | JOEFOX Watch Factory & Dubai Showroom',
        'Get catalog, quotation and sample information via WhatsApp or email. Contact our Guangzhou '
        'factory or Dubai showroom — local stock, GCC re-export, and OEM/ODM watch wholesale for '
        'Saudi Arabia, the UAE and the Middle East.'
    ),
    'blog': (
        'Watch Industry Blog | JOEFOX Watch Factory',
        'Watch buying guides, OEM knowledge and industry insights for importers in the Middle East. '
        'Guides on Saudi SASO import compliance, Dubai re-export, GCC freight and wholesale watch '
        'sourcing from the JOEFOX factory.'
    ),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://www.joefoxwatch.com')
    args = ap.parse_args()
    base = args.base.rstrip('/')

    s = requests.Session()
    r = s.post(base + '/admin/login', data={'username': USER, 'password': PASS},
               allow_redirects=True, timeout=60)
    if r.status_code != 200 or 'admin' not in r.url:
        print('登录失败:', r.status_code, r.url)
        sys.exit(1)
    print('登录成功')

    # 组装表单
    form = {}
    for k, (title, desc) in PAGES.items():
        form[f'title_{k}'] = title
        form[f'desc_{k}'] = desc

    r = s.post(base + '/admin/pages', data=form, allow_redirects=True, timeout=60)
    print('POST /admin/pages ->', r.status_code)
    if r.status_code != 200:
        print('更新失败')
        sys.exit(1)

    # 修 oem 页正文旧时间口径：sample_lead 15-20 days、mass_lead 40-50 days
    print('\n修 oem 页 lead time 旧口径...')
    r = s.post(base + '/admin/oem', data={'sample_lead': '15-20 days', 'mass_lead': '40-50 days'},
               allow_redirects=True, timeout=60)
    print('POST /admin/oem ->', r.status_code)

    # 校验
    print('\n=== 校验各页 title/desc ===')
    check_paths = {
        'home': '', 'products': 'products', 'dual': 'products?series=dual-movement',
        'quartz': 'quartz-watches', 'factory': 'our-factory', 'oem': 'oem-odm-service',
        'sample': 'sample-request', 'contact': 'contact', 'blog': 'blog',
    }
    import re
    for k, path in check_paths.items():
        url = base + '/' + path
        rr = s.get(url, timeout=60)
        t = re.search(r'<title>(.*?)</title>', rr.text, re.S)
        d = re.search(r'<meta name="description" content="(.*?)"', rr.text, re.S)
        title = t.group(1) if t else '(none)'
        desc = d.group(1) if d else '(none)'
        want_title = PAGES[k][0]
        ok_t = 'OK' if want_title in title else 'MISMATCH'
        ok_d = 'OK' if PAGES[k][1] in desc else 'MISMATCH'
        print(f'[{k}] title:{ok_t}  desc:{ok_d}  ({path})')

    print('\n全部完成')


if __name__ == '__main__':
    main()
