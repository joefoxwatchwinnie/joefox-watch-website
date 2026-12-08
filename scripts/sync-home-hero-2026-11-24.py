#!/usr/bin/env python3
# 把首页首屏文案同步到生产（banner 存的是数据库，不在代码里）
import sys, re, requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://www.joefoxwatch.com"
USER, PWD = "admin", "joefox2026"

s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (compatible; joefox-sync)"
r = s.get(BASE + "/admin/login", timeout=30)
r.raise_for_status()
r = s.post(BASE + "/admin/login", data={"username": USER, "password": PWD},
           allow_redirects=True, timeout=30)
if "/admin/login" in r.url:
    print("LOGIN FAILED", r.url); sys.exit(1)
print("login ok")

payload = {
    # 第一屏（启用）
    "title_0": "Precision you can|put your name on.",
    "subtitle_0": "Since 1990 · Guangzhou Watch Factory",
    "description_0": "Dual-movement, quartz and automatic watches made in our own factory — 200+ tooled structures, 219 models, MOQ from 100 pcs per colour.",
    "cta_text_0": "Request a quote",
    "cta_link_0": "/contact",
    "active_0": "on",
    # 第二屏：图还是占位图，先关掉，避免轮播转到一张灰图
    "title_1": "Your name on the dial.|Our hands on the bench.",
    "subtitle_1": "OEM · ODM · Private Label",
    "description_1": "Custom dials, engraved case backs, colour matching and private-label packing — on structures we have already tooled.",
    "cta_text_1": "Explore OEM & ODM",
    "cta_link_1": "/oem-odm-service",
}
r = s.post(BASE + "/admin/banners", data=payload, allow_redirects=True, timeout=60)
print("post", r.status_code, r.url)

h = s.get(BASE + "/", timeout=30).text
for k in ["Precision you can", "put your name on.", "Since 1990 · Guangzhou Watch Factory"]:
    print(("OK  " if k in h else "MISS"), k)
print("slides on page:", h.count('class="slide '))
