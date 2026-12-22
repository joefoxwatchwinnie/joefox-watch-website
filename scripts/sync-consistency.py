#!/usr/bin/env python3
"""数据一致性冲刺（2026-12-22 老板定稿口径）——只改生产数据，代码随 railway up 部署。
1. 复活 qz-9153（被历史同步脚本误伤下架，本地库 active=true）
2. OEM 页 sample_lead/mass_lead → 15–20 / 20–30 天
3. 优势[1] → 打样 15–20 天 + 三档交期
4. OEM 页 SEO meta → 新交期口径
5. 工厂页(en) 时间线 2020→2011 品牌注册 + 迪拜文案收敛
"""
import argparse
import html
import re
import sys

import requests

USER, PASS = 'admin', 'joefox2026'


def login(s, base):
    r = s.post(base + '/admin/login', data={'username': USER, 'password': PASS}, timeout=60)
    if r.status_code >= 400:
        sys.exit('login failed %s' % r.status_code)
    print('登录 OK', flush=True)


def reactivate_product(s, base, pid):
    """GET 编辑表单 → 忠实回传全部字段 + active=on。表单无 active 开关，缺失即保留，
    但这次明确传 on 以修复被误下架的状态。"""
    r = s.get(base + '/admin/products?edit=' + pid, timeout=120)
    t = r.text
    body = {}
    # input（跳过 file/checkbox 未选中的）
    for m in re.finditer(r'<input\b[^>]*>', t):
        tag = m.group(0)
        n = re.search(r'name="([^"]+)"', tag)
        if not n or re.search(r'type="(file|submit|button)"', tag):
            continue
        if re.search(r'type="checkbox"', tag) and not re.search(r'checked', tag):
            continue
        v = re.search(r'value="([^"]*)"', tag)
        val = html.unescape(v.group(1)) if v else ''
        body[n.group(1)] = val
    # select
    for m in re.finditer(r'<select\b[^>]*name="([^"]+)"[^>]*>(.*?)</select>', t, re.S):
        n, inner = m.group(1), m.group(2)
        sel = re.search(r'<option[^>]*selected[^>]*value="([^"]*)"', inner) or re.search(r'<option[^>]*value="([^"]*)"[^>]*selected', inner)
        body[n] = html.unescape(sel.group(1)) if sel else ''
    # textarea
    for m in re.finditer(r'<textarea\b[^>]*name="([^"]+)"[^>]*>(.*?)</textarea>', t, re.S):
        body[m.group(1)] = html.unescape(m.group(2))
    body['active'] = 'on'
    body.pop('gallery_files', None)
    for k in list(body):
        if k.startswith('color_img_'):
            body.pop(k)
    r2 = s.post(base + '/admin/products/' + pid, data=body, timeout=120, allow_redirects=True)
    print('  复活 %s: POST %s' % (pid, r2.status_code), flush=True)
    check = s.get(base + '/product/' + pid, timeout=60)
    print('  校验 /product/%s → %s' % (pid, check.status_code), flush=True)
    return check.status_code == 200


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://www.joefoxwatch.com')
    args = ap.parse_args()
    base = args.base.rstrip('/')

    s = requests.Session()
    s.headers['User-Agent'] = 'joefox-consistency/1.0'
    login(s, base)

    # 1) 复活 qz-9153
    ok = reactivate_product(s, base, 'qz-9153')
    print('  qz-9153 复活', '成功' if ok else '失败', flush=True)

    # 2) OEM 页周期
    r = s.post(base + '/admin/oem', data={
        'sample_lead': '15–20 days',
        'mass_lead': '20–30 days',
    }, timeout=120, allow_redirects=True)
    print('  OEM 周期更新:', r.status_code, flush=True)

    # 3) 优势[1] 三档交期
    r = s.post(base + '/admin/advantages', data={
        'title_1': 'Samples in 15–20 Days',
        'desc_1': ('Stock models ship in 7–15 days; standard production 20–30 days after sample '
                   'approval; custom projects 40–50 days. Reference times, confirmed per model.'),
    }, timeout=120, allow_redirects=True)
    print('  优势[1] 更新:', r.status_code, flush=True)

    # 4) OEM 页 SEO meta（先取当前 title 防清空）
    pg = s.get(base + '/admin/pages', timeout=60)
    mt = re.search(r'name="title_oem"[^>]*value="([^"]*)"', pg.text)
    title_oem = html.unescape(mt.group(1)) if mt else 'OEM & ODM Watch Manufacturing'
    r = s.post(base + '/admin/pages', data={
        'title_oem': title_oem,
        'desc_oem': ('Private label watch manufacturing: custom dial, logo engraving, MOQ 100-300 pcs, '
                     'samples in 15–20 days, standard production 20–30 days and custom projects 40–50 days. '
                     'Reference lead times, confirmed per model.'),
    }, timeout=120, allow_redirects=True)
    print('  OEM SEO meta 更新:', r.status_code, flush=True)

    # 5) 工厂页(en)：时间线 2020→2011 + 迪拜文案收敛
    fp_fields = {
        'f_milestones.items.1.year': '2011',
        'f_milestones.items.1.title': 'JOEFOX Brand Registered',
        'f_milestones.items.1.text': ('The JOEFOX brand was registered — dual business model: self-owned '
                                      'brand + OEM manufacturing. Exports now reach 20+ countries.'),
        'f_milestones.items.2.year': '2019',
        'f_milestones.items.2.title': 'Global Hypermarket OEM',
        'f_milestones.items.2.text': ('Certified bulk supplier for Walmart, Germany Lidl and global '
                                      'hypermarkets — proven large-order capacity.'),
        'f_dubai.text': ('Selected JOEFOX models and samples are stocked and on display at our partner '
                         'showroom NANO WATCHES TRAINING L.L.C — visit us in Deira, Dubai to see the watches '
                         'in person. Please confirm locally available models with our team in advance.'),
    }
    r = s.post(base + '/admin/factory-page', data=fp_fields, timeout=120, allow_redirects=True)
    print('  工厂页(en) 更新:', r.status_code, flush=True)

    # 6) 线上验证
    print('线上验证:', flush=True)
    checks = []
    c = s.get(base + '/products', timeout=60)
    m = re.search(r'(\d+) models found', c.text)
    checks.append(('目录总数=219', m and m.group(1) == '219'))
    checks.append(('qz-9153 上架', s.get(base + '/product/qz-9153', timeout=60).status_code == 200))
    oem = s.get(base + '/oem-odm-service', timeout=60)
    checks.append(('OEM 页 15–20 days', '15–20 days' in oem.text))
    checks.append(('OEM 页 setup fee 说明', 'setup fee' in oem.text))
    fac = s.get(base + '/our-factory', timeout=60)
    checks.append(('工厂页时间线 2011 Brand Registered', 'Brand Registered' in fac.text))
    checks.append(('工厂页无 2020 Independent', 'Independent Brand Launch' not in fac.text))
    checks.append(('工厂页迪拜 Selected models', 'Selected JOEFOX models' in fac.text))
    checks.append(('工厂页保留 Walmart', 'Walmart' in fac.text))
    idx = s.get(base + '/', timeout=60)
    checks.append(('首页无 2020 tab', '>2020<' not in idx.text))
    checks.append(('首页 mold 措辞', 'New case mold' in idx.text))
    con = s.get(base + '/contact', timeout=60)
    checks.append(('样品 15–20 days', '15–20 days' in con.text))
    for name, okk in checks:
        print(('  OK  ' if okk else '  MISS'), name, flush=True)
    bad = [n for n, o in checks if not o]
    print('完成' if not bad else '存在未通过项: %s' % bad, flush=True)


if __name__ == '__main__':
    main()
