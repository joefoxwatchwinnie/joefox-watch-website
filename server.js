const express = require('express');
const session = require('express-session');
const expressLayouts = require('express-ejs-layouts');
const path = require('path');
const fs = require('fs');
const bcrypt = require('bcryptjs');
const db = require('./lib/db');

// 中文 CMS 镜像播种：随代码携带 lib/cms-zh.json，生产库缺 key 时自动写入（幂等）
(function seedZhCms() {
  try {
    let seeded = [];
    for (const f of ['cms-zh.json', 'cms-ar.json']) {
      const zh = JSON.parse(fs.readFileSync(path.join(__dirname, 'lib', f), 'utf8'));
      ['contact_zh', 'oem_zh', 'factory_page_zh', 'contact_ar', 'oem_ar', 'factory_page_ar'].forEach(k => {
        if (!db.getZh(k) && zh[k]) { db.setZh(k, zh[k]); seeded.push(k); }
      });
    }
    if (seeded.length) console.log('[i18n] seeded zh CMS mirrors:', seeded.join(', '));
  } catch (e) { /* cms-zh.json 缺失不影响启动 */ }
})();

// 工厂页增量播种：把 capabilities 真实车间图 / 认证 / 车间巡礼 随代码带到生产库。
// 用版本标记幂等——只在首次（生产库还没有 _fpPatchV 标记）写入，之后老板在后台
// 编辑这些字段也不会被启动播种覆盖回旧值。
(function seedFactoryPagePatch() {
  try {
    const patch = JSON.parse(fs.readFileSync(path.join(__dirname, 'lib', 'factory-page-patch.json'), 'utf8'));
    const fp = db.getFactoryPage() || {};
    if (String(fp._fpPatchV || '') !== String(patch.v)) {
      if (patch.hero) fp.hero = patch.hero;
      if (patch.why) fp.why = patch.why;
      if (patch.capabilities) fp.capabilities = patch.capabilities;
      if (patch.trust_certifications) {
        fp.trust = fp.trust || {};
        fp.trust.certifications = patch.trust_certifications;
      }
      if (patch.tour) fp.tour = patch.tour;
      if (patch.qc_step5 && fp.qc && Array.isArray(fp.qc.steps) && fp.qc.steps[4]) fp.qc.steps[4] = patch.qc_step5;
      if (patch.qc_step4 && fp.qc && Array.isArray(fp.qc.steps) && fp.qc.steps[3]) fp.qc.steps[3] = patch.qc_step4;
      fp._fpPatchV = patch.v;
      db.updateFactoryPage(fp);
      console.log('[factory] seeded factory-page patch v' + patch.v + ' (hero/why/capabilities/tour/certifications/qc)');
    }
  } catch (e) { /* patch 缺失不影响启动 */ }
})();

// 数据修复播种 v1+v2（2026-12-30 老板定稿口径）：
// ① specs.case 剥离表带文案（表带信息在 strap 字段）
// ② moq_mixed 全站统一 300（每色 100、混色单总数 ≥300）
// ③ 日历机芯/钢带加价注明 RMB
// ④ 色名去重后缀 (n) → · Style n\n// v2: ⑤ 摘除 dm-24007 相册孤儿粉色图 c08（粉色款已删，图成孤儿）
// 版本标记幂等，跑一次即停。
(function seedDataFix() {
  try {
    if ((parseInt(String(db.getZh('_dataFixV') || '0'), 10) || 0) >= 2) return;
    const CASE_STRAP = /,\s*[^,]*strap\s*$/i;
    const RMB = /extra\s*[\uFFE5\u00A5]\s*(\d+)\s*per\s*piece/i;
    let nCase = 0, nMoq = 0, nRmb = 0, nLab = 0, nGal = 0;
    db.update(data => {
      (data.products || []).forEach(p => {
        const sp = p.specs || {};
        if (typeof sp.case === 'string' && CASE_STRAP.test(sp.case)) {
          const strapPart = (sp.case.match(/,\s*([^,]*strap)\s*$/i) || [])[1] || '';
          sp.case = sp.case.replace(CASE_STRAP, '').trim();
          if (strapPart && !sp.strap) sp.strap = strapPart.trim();
          nCase++;
        }
        if (String(p.moq_mixed || '') !== '300') { p.moq_mixed = '300'; nMoq++; }
        if (p.japanese_option && RMB.test(p.japanese_option)) { p.japanese_option = p.japanese_option.replace(RMB, 'extra \u00A5$1/pc (RMB)'); nRmb++; }
        if (typeof sp.strap === 'string' && RMB.test(sp.strap)) { sp.strap = sp.strap.replace(RMB, 'extra \u00A5$1/pc (RMB)'); nRmb++; }
        (p.color_options || []).forEach(c => {
          if (c.label && /\((\d+)\)\s*$/.test(c.label)) { c.label = c.label.replace(/\((\d+)\)\s*$/, '\u00B7 Style $1'); nLab++; }
        });
      });
      return null;
    });
    db.update(data => {
      (data.products || []).forEach(p => {
        if (p.id === 'dm-24007' && Array.isArray(p.gallery)) {
          const before = p.gallery.length;
          p.gallery = p.gallery.filter(g => g !== '/uploads/products/24007-c08.jpg');
          if (p.gallery.length !== before) nGal++;
        }
      });
      return null;
    });
    db.setZh('_dataFixV', '2');
    console.log('[data-fix] v2 applied: case=' + nCase + ' moq=' + nMoq + ' rmb=' + nRmb + ' labels=' + nLab + ' orphanGallery=' + nGal);
  } catch (e) { console.error('[data-fix] failed:', e.message); }
})();

// 数据一致性补丁 v2（2026-12-22 老板定稿口径）：zh/ar 镜像里的年份时间线（品牌 2011）、
// 迪拜「全系列现货」收敛为「精选型号与样品」、OEM 打样/量产周期对齐 15–20 / 20–30 天。
// 版本标记幂等——只写一次，之后老板在后台的编辑不会被覆盖。
(function seedConsistencyPatch() {
  try {
    const patch = JSON.parse(fs.readFileSync(path.join(__dirname, 'lib', 'consistency-patch.json'), 'utf8'));
    if (String(db.getZh('_consistencyV') || '') === String(patch.v)) return;
    if (patch.oem_en) db.updateOEM(patch.oem_en);
    if (patch.oem_zh) db.setZh('oem_zh', Object.assign({}, db.getZh('oem_zh') || {}, patch.oem_zh));
    if (patch.oem_ar) db.setZh('oem_ar', Object.assign({}, db.getZh('oem_ar') || {}, patch.oem_ar));
    // pages_* 键通配：pages_oem / pages_home …（合并进对应 page meta）
    Object.keys(patch).filter(k => k.startsWith('pages_')).forEach(k => {
      const pageKey = k.slice(6);
      db.updatePages({ [pageKey]: Object.assign({}, db.getPage(pageKey), patch[k]) });
    });
    // trade 条款覆盖（certs 拆分等）：合并进 settings.trade
    if (patch.trade) {
      const st = db.getSettings() || {};
      db.updateSettings(Object.assign({}, st, { trade: Object.assign({}, st.trade || {}, patch.trade) }));
    }
    // banners：按 id 合并（cta 文案等）
    if (patch.banners && Array.isArray(patch.banners)) {
      const cur = db.getBanners() || [];
      db.updateBanners(cur.map(b => {
        const up = patch.banners.find(x => x.id === b.id);
        return up ? Object.assign({}, b, up) : b;
      }));
    }
    ['factory_page_zh', 'factory_page_ar'].forEach(k => {
      const p = patch[k];
      if (!p) return;
      const fp = Object.assign({}, db.getZh(k) || {});
      if (p.hero) fp.hero = p.hero;
      if (p.why) fp.why = p.why;
      if (p.capabilities) fp.capabilities = p.capabilities;
      if (p.tour) fp.tour = p.tour;
      if (p.milestones) fp.milestones = p.milestones;
      if (p.dubai_text && fp.dubai) fp.dubai = Object.assign({}, fp.dubai, { text: p.dubai_text });
      db.setZh(k, fp);
    });
    db.setZh('_consistencyV', String(patch.v));
    console.log('[i18n] applied consistency patch v' + patch.v);
  } catch (e) { /* patch 缺失不影响启动 */ }
})();
const { t, langs, langNames } = require('./lib/i18n');
const { sendInquiryEmails } = require('./lib/mailer');
const { upload, pdfUpload, uploadMixed, inquiryUpload, deleteUpload, optimizeImage, ensureMobileVariant } = require('./lib/upload');
const quote = require('./lib/quote');
const packaging = require('./lib/packaging');
const quotationFile = require('./lib/quotation-file');
const config = require('./config');

// 把站内相对路径转成绝对 URL（og:image / 结构化数据必须有绝对地址）
function absUrl(u, base) {
  if (!u) return '';
  if (/^https?:\/\//i.test(u)) return u;
  const b = String(base || '').replace(/\/$/, '');
  return b + (u.startsWith('/') ? u : '/' + u);
}

// ---------- 批发交易条款（包装 / 交期 / 付款 / 认证）----------
// 批发买家在询盘前必须确认的四件事：怎么装箱、多久交货、怎么付款、有什么认证。
// 这些是工厂口径，全站产品页、首页、工厂页、打样页共用一份，避免各页写的不一致。
// 后台 Settings 里可改；数据库没有 trade 字段时用这里的默认值，所以部署即生效。
const TRADE_DEFAULTS = {
  pack_boxed: '100 pcs / carton (each watch in a gift box)',
  pack_bulk: '200 pcs / carton (poly bag, no gift box)',
  pack_note: 'Carton size, gross weight and CBM are confirmed per model, calculated from the actual product weight. PPWR-ready packaging is available for EU orders.',
  sample_lead: '15–20 days',
  bulk_lead: '20–30 days after sample approval for standard orders (custom projects 50–60 days)',
  bulk_note: 'The exact schedule depends on the model, colour split and order quantity.',
  // 现货款（热卖常备库存）：不需要打样，确认订单后直接出货
  ready_days: '7–15',
  ready_note: 'Stock is held for this model — no sampling needed for repeat designs.',
  payment: 'T/T (XTransfer accepted)',
  certs: 'BSCI'
};

// og:image 只接受位图；SVG 占位图在社媒和 Google 里都不会显示
const OG_IMG_RE = /\.(jpe?g|png|webp|gif)(\?|$)/i;
function pickOgImage(candidates, base) {
  for (const u of (candidates || [])) {
    if (typeof u === 'string' && OG_IMG_RE.test(u)) return absUrl(u, base);
  }
  return '';
}

const app = express();

app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));
app.use(expressLayouts);
app.set('layout', 'admin/layout');
app.set('layout extractScripts', true);
app.set('layout extractStyles', true);

app.use(express.urlencoded({ extended: true }));
app.use(express.json());
// 静态资源缓存：之前 max-age=0，客户每次翻页/回访都要向服务器重新验证每张图。
// 品牌图（assets，随代码发布，基本不变）缓存一年；产品图（uploads，后台可能原路径替换）
// 缓存 30 天不 immutable——换图后老访客最多 30 天看到旧图，急换可找我在 URL 加版本号。
const YEAR = 1000 * 60 * 60 * 24 * 365;
const MONTH = 1000 * 60 * 60 * 24 * 30;
app.use('/assets', express.static(path.join(__dirname, 'public', 'assets'), { maxAge: YEAR, immutable: true }));
app.use(express.static(path.join(__dirname, 'public'), { maxAge: MONTH, setHeaders(res, filePath) {
  const base = path.basename(filePath);
  if (filePath.endsWith('.html') || base === 'robots.txt' || base === 'sitemap.xml') res.setHeader('Cache-Control', 'no-cache');
} }));

// Product images and user uploads are persisted via the single volume mounted at /app/data
const dataUploadsDir = path.join(__dirname, 'data', 'uploads');
fs.mkdirSync(dataUploadsDir, { recursive: true });
app.use('/uploads', express.static(dataUploadsDir, { maxAge: MONTH }));
// Seeded catalog images shipped with the repo
app.use('/uploads/products', express.static(path.join(__dirname, 'public', 'uploads', 'products'), { maxAge: MONTH }));

app.use(session({
  secret: config.sessionSecret,
  resave: false,
  saveUninitialized: false,
  cookie: { maxAge: 1000 * 60 * 60 * 24 }
}));

// ---------- canonical host ----------
// 站点正式域名是 www.joefoxwatch.com。裸域与 railway 预览域名如果也返回 200，
// 整个站会变成两份/三份重复内容，Search Console 就会报“备用网页（有适当的规范标记）”。
const CANONICAL_HOST = 'www.joefoxwatch.com';
const CANONICAL_ORIGIN = 'https://' + CANONICAL_HOST;
app.use((req, res, next) => {
  const host = String(req.headers.host || '').toLowerCase().split(':')[0];
  if (host === 'joefoxwatch.com') {
    // 裸域 301 到 www 时，剥离 ?cur= / ?lang= 切换参数，避免产生
    // 「joefoxwatch.com/?cur=USD -> www/?cur=USD -> www/」这种重定向链
    // （这正是 Search Console「网页会自动重定向」361 个页面的根因）。
    const keep = Object.keys(req.query).filter(k => k !== 'cur' && k !== 'lang');
    const qs = keep.map(k => k + '=' + encodeURIComponent(String(req.query[k]))).join('&');
    return res.redirect(301, CANONICAL_ORIGIN + req.path + (qs ? '?' + qs : ''));
  }
  // 预览域名 / 内网健康检查：照常服务，但永远不进索引
  if (host && host !== CANONICAL_HOST &&
      !host.startsWith('localhost') && !host.startsWith('127.') && !host.startsWith('192.168.')) {
    res.set('X-Robots-Tag', 'noindex, nofollow');
  }
  next();
});

// 中文会话用 _zh 镜像深度覆盖 CMS 英文数据；镜像缺失或为空的字段回退英文
function zhMerge(en, zh) {
  if (zh === undefined || zh === null || zh === '') return en;
  if (Array.isArray(en)) {
    if (!Array.isArray(zh)) return en;
    return en.map((item, i) => (zh[i] === undefined ? item : (item && typeof item === 'object' ? zhMerge(item, zh[i]) : zh[i])));
  }
  if (en && typeof en === 'object') {
    const out = { ...en };
    for (const k of Object.keys(zh)) out[k] = zhMerge(en ? en[k] : undefined, zh[k]);
    return out;
  }
  return zh;
}
function withLang(req, en, base) {
  const lang = req.session.lang || 'en';
  if (lang === 'en') return en;
  return zhMerge(en, db.getZh(base + '_' + lang));
}
// ---------- i18n & currency middleware ----------
app.use((req, res, next) => {
  const settings = db.getSettings();
  // language (multi-language ready: en / ru / ar with RTL)
  if (req.query.lang && langs.includes(req.query.lang)) req.session.lang = req.query.lang;
  const lang = req.session.lang || 'en';
  // currency (multi-currency display, prices stored in CNY)
  if (req.query.cur && settings.currency_rates && settings.currency_rates[req.query.cur]) req.session.cur = req.query.cur;
  const cur = req.session.cur || settings.currency_default || 'USD';
  const rate = (settings.currency_rates && settings.currency_rates[cur]) || 1;
  const symbol = (settings.currency_symbols && settings.currency_symbols[cur]) || '';
  res.locals.lang = lang;
  res.locals.langs = langs;
  res.locals.langNames = langNames;
  res.locals.t = (key) => t(lang, key);
  res.locals.dir = lang === 'ar' ? 'rtl' : 'ltr';
  res.locals.currency = cur;
  res.locals.currencySymbol = symbol;
  res.locals.fmtPrice = (cny) => {
    const v = cny * rate;
    const digits = cur === 'CNY' ? 2 : (v >= 100 ? 1 : 2);
    return symbol + v.toFixed(digits);
  };
  // 卡片起价：与产品页口径一致。整款配色统一加价时（baked），详情页会把加价折进阶梯价，
  // 列表与首页的 from 价也必须同步加上，否则同一款出现「列表 6.30 / 详情 7.42」两个数。
  res.locals.cardUnit = (p) => {
    const tiers = (p && p.tiers) || [];
    if (!tiers.length) return null;
    const base = Number(tiers[tiers.length - 1].price) || 0;
    const cos = (p.color_options) || [];
    if (!cos.length) return base;
    const surs = cos.map(c => Number(c.sur) || 0);
    if (!surs.every(s => s > 0)) return base;
    const uniq = [...new Set(surs)];
    return uniq.length === 1 ? base + uniq[0] : base;
  };
  res.locals.user = req.session.user || null;
  res.locals.success = req.session.success || null;
  res.locals.error = req.session.error || null;
  delete req.session.success;
  delete req.session.error;
  res.locals.whatsappLink = 'https://wa.me/' + String(settings.whatsapp || '').replace(/\D/g, '');
  // 交易条款：后台设置优先，缺省用工厂口径默认值
  res.locals.trade = Object.assign({}, TRADE_DEFAULTS, settings.trade || {});
  // 在线客服：默认用站内弹窗（零依赖），后台填了 Crisp/Tawk 的 ID 就换成第三方客服
  res.locals.chatProvider = settings.chat_provider || 'builtin';
  res.locals.chatId = settings.chat_id || '';
  // 包装选项：产品页选、清单页改、报价单与 Excel 印出来，共用这一份
  res.locals.packaging = packaging;
  res.locals.boxOptions = packaging.BOXES;
  res.locals.boxSur = packaging.BOX_SUR;

  // canonical：只保留真正区分内容的参数，避免 ?cur= / ?lang= 这类变体被当成独立页面。
  // 之前 canonical 只取 req.path，导致 sitemap 里的 /products?series=quartz 自己声明
  // “我是 /products 的副本”，Google 只能把它归到“备用网页”。
  const siteBase = String(settings.site_url || CANONICAL_ORIGIN).replace(/\/$/, '');
  const canonKeys = ['series', 'category', 'movement'];
  const canonQuery = canonKeys
    .filter(k => req.query[k])
    .map(k => k + '=' + encodeURIComponent(String(req.query[k])))
    .join('&');
  const cleanPath = req.path === '/' ? '/' : req.path.replace(/\/+$/, '');
  // 首页 canonical 必须带结尾斜杠 /，否则 Google 会自己规范化成 / 并判定
  // 「Google 选择的规范网页与用户指定的不同」（正是 Search Console 最新报错）。
  res.locals.canonicalBase = siteBase + (cleanPath === '/' ? '/' : cleanPath) + (canonQuery ? '?' + canonQuery : '');
  res.locals.canonicalPath = cleanPath || '/';
  // hreflang 体系：?lang=zh / ?lang=ar 变体直接 200 渲染目标语言（不再 301），
  // 并自声明 canonical，这样 Google 把它们当作独立语言版本而非英文页的副本。
  // 英文是默认版本，?lang=en 与干净 URL 等价，canonical 不带参数。
  const langParam = (req.query.lang && langs.includes(req.query.lang)) ? req.query.lang : null;
  const selfLang = langParam && langParam !== 'en' ? langParam : null;
  if (selfLang) {
    // 非英文语言变体：不索引（买家走 WhatsApp/邮件/投放，不靠 Google 搜多语言长尾）。
    // canonical 仍自指向，配合 hreflang 让 Google 理解各语言版本对应关系即可。
    const sep = canonQuery ? '&' : '?';
    res.locals.canonicalUrl = res.locals.canonicalBase + sep + 'lang=' + selfLang;
    res.locals.robotsNoindex = true;
  } else {
    res.locals.canonicalUrl = res.locals.canonicalBase;
  }
  res.locals.hreflangParam = selfLang;
  // 站内搜索 / 跟踪参数生成的是无限变体，标 noindex 但保留链接权重
  const junk = Object.keys(req.query).filter(k => !canonKeys.includes(k) && !['cur', 'lang', 'utm_source', 'utm_medium', 'utm_campaign'].includes(k));
  if (junk.length || req.query.q) res.locals.robotsNoindex = true;
  // 订货清单、报价单属于“工具页/客户专属单据”，不留索引痕迹
  if (cleanPath === '/order-list' || cleanPath.startsWith('/quotation')) res.locals.robotsNoindex = true;
  next();
});

// ---------- URL 规范化（301） ----------
// 1. 非根路径结尾斜杠 -> 去掉（原来 /products/ 会 200 出第二份页面）
// 2. ?cur= 切换参数 -> 会话已记下，301 回干净 URL，不再产生可索引变体
// 3. ?lang=en 与英文版等价 -> 301 回干净 URL；?lang=zh/ar 直接渲染（noindex，仅供访客切换）
app.use((req, res, next) => {
  if (req.method !== 'GET' && req.method !== 'HEAD') return next();
  const trailing = req.path.length > 1 && req.path.endsWith('/');
  if (trailing) {
    const qs = Object.keys(req.query).map(k => k + '=' + encodeURIComponent(String(req.query[k]))).join('&');
    const base = req.path.replace(/\/+$/, '') || '/';
    return res.redirect(301, base + (qs ? '?' + qs : ''));
  }
  if (req.query.cur || req.query.lang === 'en') {
    const keep = Object.keys(req.query).filter(k => k !== 'cur' && k !== 'lang');
    const qs = keep.map(k => k + '=' + encodeURIComponent(String(req.query[k]))).join('&');
    return res.redirect(301, req.path + (qs ? '?' + qs : ''));
  }
  return next();
});

// 语言/货币切换：改成 POST，不再用 <a href="?cur="> 这种可被爬虫抓取的链接
app.post('/prefs', (req, res) => {
  const settings = db.getSettings();
  const { cur, lang } = req.body || {};
  if (cur && settings.currency_rates && settings.currency_rates[cur]) req.session.cur = cur;
  if (lang && langs.includes(lang)) req.session.lang = lang;
  res.json({ ok: true, cur: req.session.cur || null, lang: req.session.lang || null });
});

function requireAuth(req, res, next) {
  if (req.session && req.session.user) return next();
  req.session.error = 'Please login first';
  res.redirect('/admin/login');
}

function flash(req, type, msg) {
  req.session[type] = msg;
}

// ===================== PUBLIC FRONTEND =====================

app.get('/', (req, res) => {
  const settings = db.getSettings();
  const featured = db.getProducts().filter(p => p.series === 'dual-movement').slice(0, 8);
  const featuredQuartz = db.getProducts().filter(p => p.series === 'quartz').slice(0, 8);
  const BEST_SELLER_IDS = ['dm-1514', 'dm-3010', 'dm-1730', 'dm-2555', 'dm-24007', 'dm-1523B'];
  const bestSellers = BEST_SELLER_IDS.map(id => db.getProducts().find(p => p.id === id)).filter(Boolean);
  const fp = db.getFactoryPage() || {};
  const data = {
    settings, banners: db.getBanners(), highlights: db.getHighlights(),
    factory: db.getFactory(), oem: db.getOEM(), featured, featuredQuartz, bestSellers, advantages: db.getAdvantages(),
    contact: db.getContact(), footer: db.getFooter(), dubai: fp.dubai || null
  };
  const meta = db.getPage('home');
  res.render('public/index', {
    layout: 'public/layout', page: 'home', path: req.path, meta, ...data,
    ogImage: pickOgImage(
      db.getBanners().map(b => b.image)
        .concat(featured.map(p => p.image), db.getFactory().image, db.getFactory().photo),
      settings.site_url)
  });
});

// Unified B2B catalog with series / movement / keyword filters
app.get('/products', (req, res) => {
  const settings = db.getSettings();
  const series = req.query.series || '';
  const movement = req.query.movement || '';
  const category = req.query.category || '';
  const q = (req.query.q || '').trim();
  let products = db.getProducts();
  if (series) products = products.filter(p => p.series === series);
  if (category) products = products.filter(p => (p.category || '') === category);
  if (movement) products = products.filter(p => (p.movement || '').toLowerCase().includes(movement.toLowerCase()));
  if (q) products = products.filter(p =>
    [p.model, p.name, p.title, p.description].join(' ').toLowerCase().includes(q.toLowerCase()));
  const data = {
    settings, products, filters: { series, movement, category, q },
    footer: db.getFooter()
  };
  const meta = db.getPage('products');
  res.render('public/products', {
    layout: 'public/layout', page: 'products', path: req.path, meta, ...data,
    ogImage: pickOgImage(products.map(p => p.image), settings.site_url)
  });
});

// Aliases for legacy / series landing pages
app.get('/dual-movement-watches', (req, res) => res.redirect(301, '/products?series=dual-movement'));
app.get('/quartz-watches', (req, res) => res.redirect(301, '/products?series=quartz'));

// Product detail with tier pricing & MOQ
app.get('/product/:id', (req, res) => {
  const settings = db.getSettings();
  const product = db.getProduct(req.params.id);
  if (!product || !product.active) return res.status(404).render('public/404', { layout: 'public/layout', path: req.path, settings, footer: db.getFooter(), meta: { title: 'Not Found', meta_description: '' }, page: '' });
  const related = db.getProducts().filter(p => p.series === product.series && p.id !== product.id).slice(0, 4);
  const meta = {
    title: `${product.model} ${product.name} | Wholesale & OEM - JOEFOX`,
    meta_description: `${product.name} (${product.model}) ${product.title || ''}. MOQ ${product.moq_mono || 100} pcs, tier FOB pricing, OEM/ODM supported. Contact JOEFOX watch factory for quotation.`
  };
  res.render('public/product-detail', {
    layout: 'public/layout', page: 'product', path: req.path, meta,
    settings, product, related, footer: db.getFooter(),
    ogImage: pickOgImage([product.image].concat(product.gallery || []), settings.site_url),
    ogType: 'product'
  });
});

// 清单页按需取颜色：购物车里通常只有几款，没必要把整个产品库塞进页面
app.get('/api/colors', (req, res) => {
  const ids = String(req.query.ids || '').split(',').map(s => s.trim()).filter(Boolean).slice(0, 60);
  const out = {};
  ids.forEach(id => {
    const p = db.getProduct(id);
    if (!p) return;
    out[id] = {
      image: p.image || '',
      colors: (p.color_options || []).map(c => ({
        label: c.label || c.name || '',
        sur: Number(c.sur) || 0,
        image: c.image || ''
      })).filter(c => c.label)
    };
  });
  res.set('Cache-Control', 'public, max-age=300');
  res.json(out);
});

// 博客全文搜索：匹配标题 + 摘要 + 正文(content) + 中文正文(content_zh)
app.get('/api/blog-search', (req, res) => {
  const q = String(req.query.q || '').trim().toLowerCase();
  if (!q) return res.json({ results: [] });
  const strip = (s) => String(s || '').replace(/<[^>]*>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').toLowerCase();
  const hits = db.getPosts()
    .filter(p => {
      const hay = strip(p.title) + ' ' + strip(p.excerpt) + ' ' + strip(p.content) + ' ' + strip(p.content_zh);
      return hay.indexOf(q) !== -1;
    })
    .map(p => p.slug);
  res.set('Cache-Control', 'no-store');
  res.json({ results: hits });
});

// 访客统计埋点：前端页面加载后上报。记录 path / 博客 slug / 国家 / referer。
// 国家优先用 Cloudflare 的 CF-IPCountry（免费），再 fallback 到 Accept-Language。
app.post('/api/track', (req, res) => {
  try {
    const body = req.body || {};
    const path = String(body.path || req.headers.referer || '').replace(/^https?:\/\/[^/]+/, '') || '/';
    const slug = String(body.slug || '');
    let country = String(req.headers['cf-ipcountry'] || '').trim().toUpperCase();
    if (!country) {
      // fallback：从 Accept-Language 猜地区（粗粒度）
      const al = String(req.headers['accept-language'] || '');
      const m = al.match(/[-,]([A-Za-z]{2})($|,|;)/) || al.match(/^([A-Za-z]{2})[-_,;]/);
      if (m) country = m[1].toUpperCase();
    }
    // 只记录站内页面访问，跳过后台和 API/静态资源
    if (path.startsWith('/admin') || path.startsWith('/api/') || /\.[a-z0-9]{2,4}$/i.test(path)) {
      return res.json({ ok: true, skipped: true });
    }
    db.trackVisit({ path, slug, country, referer: req.headers.referer || '' });
    res.set('Cache-Control', 'no-store');
    res.json({ ok: true });
  } catch (e) {
    res.set('Cache-Control', 'no-store');
    res.json({ ok: false });
  }
});

app.get('/our-factory', (req, res) => {
  const settings = db.getSettings();
  const data = { settings, factory: db.getFactory(), factoryPage: withLang(req, db.getFactoryPage(), 'factory_page'), advantages: db.getAdvantages(), footer: db.getFooter() };
  const meta = db.getPage('factory');
  res.render('public/our-factory', { layout: 'public/layout', page: 'factory', path: req.path, meta, ...data });
});

app.get('/oem-odm-service', (req, res) => {
  const settings = db.getSettings();
  const data = { settings, oem: withLang(req, db.getOEM(), 'oem'), footer: db.getFooter() };
  const meta = db.getPage('oem');
  res.render('public/oem-odm-service', { layout: 'public/layout', page: 'oem', path: req.path, meta, ...data });
});

app.get('/sample-request', (req, res) => {
  const settings = db.getSettings();
  const data = {
    settings, footer: db.getFooter(),
    products: db.getProducts(),
    preselect: req.query.product || ''
  };
  const meta = db.getPage('sample');
  res.render('public/sample-request', { layout: 'public/layout', page: 'sample', path: req.path, meta, ...data });
});

app.get('/contact', (req, res) => {
  const settings = db.getSettings();
  const fp = db.getFactoryPage() || {};
  const leadType = ['wholesale', 'oem', 'general'].includes(req.query.type) ? req.query.type : '';
  const data = {
    settings, contact: withLang(req, db.getContact(), 'contact'), footer: db.getFooter(),
    products: db.getProducts(), preselect: req.query.product || '', leadType, dubai: fp.dubai || null
  };
  const meta = db.getPage('contact');
  res.render('public/contact', { layout: 'public/layout', page: 'contact', path: req.path, meta, ...data });
});

// ---------- Blog ----------
app.get('/blog', (req, res) => {
  const settings = db.getSettings();
  const posts = db.getPosts();
  const data = { settings, posts, footer: db.getFooter() };
  const meta = db.getPage('blog');
  res.render('public/blog', {
    layout: 'public/layout', page: 'blog', path: req.path, meta, ...data,
    ogImage: pickOgImage(posts.map(p => p.image), settings.site_url)
  });
});

app.get('/blog/:slug', (req, res) => {
  const post = db.getPost(req.params.slug);
  if (!post) return res.status(404).render('public/404', { layout: 'public/layout', page: '', path: req.path, meta: { title: 'Not Found' }, settings: db.getSettings(), footer: db.getFooter() });
  const settings = db.getSettings();
  const recent = db.getPosts().filter(p => p.slug !== post.slug).slice(0, 3);
  const picked = (post.related || []).map(sl => db.getPost(sl)).filter(Boolean);
  const data = { settings, post, recent: picked.length ? picked : recent, footer: db.getFooter() };
  const meta = { title: `${post.title} | JOEFOX Watch Factory`, meta_description: post.excerpt || '' };
  res.render('public/blog-detail', {
    layout: 'public/layout', page: 'blog', path: req.path, meta, ...data,
    ogImage: absUrl(post.image, settings.site_url),
    ogType: 'article'
  });
});

// ---------- Inquiry / sample / order-list submission ----------

// 统一校验：姓名 +（邮箱 或 WhatsApp）即可，不再强制邮箱。
// 很多非洲/中东/南美买家只有 WhatsApp，强制填邮箱是最大的一处弃填原因。
function validateContact(body, opts) {
  const o = opts || {};
  const name = String(body.name || '').trim();
  const email = String(body.email || '').trim();
  const phone = String(body.phone || '').trim();
  const message = String(body.message || '').trim();
  if (!name) return { error: 'Please tell us your name.' };
  if (!email && !phone) return { error: 'Please leave an email or a WhatsApp number so we can send the quotation.' };
  if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) return { error: 'That email address does not look right. Please check it.' };
  if (!o.allowEmptyMessage && !message) return { error: 'Please describe what you need.' };
  return { name, email, phone, message };
}

// 询盘落库 + 发信，单款询盘、多款清单、站内客服留言共用
async function createInquiry(settings, fields) {
  const inquiry = db.addInquiry(fields);
  const mail = await sendInquiryEmails(settings, inquiry);
  db.updateInquiry(inquiry.id, { email_sent: mail.sent });
  return inquiry;
}

// 询盘类型打标 + 来源页追踪（OEM 页、产品页等入口统一汇入 /contact）
const LEAD_TYPES = ['general', 'wholesale', 'oem'];
function inquirySource(req) {
  if (req.body && req.body.source) return String(req.body.source).slice(0, 60);
  try {
    const ref = req.headers && req.headers.referer;
    return ref ? new URL(ref).pathname.slice(0, 60) : '';
  } catch (e) { return ''; }
}

async function handleInquiry(req, res, type) {
  const settings = db.getSettings();
  const v = validateContact(req.body);
  if (v.error) {
    flash(req, 'error', v.error);
    return res.redirect(req.headers.referer || '/contact');
  }
  const product = req.body.product_id ? db.getProduct(req.body.product_id) : null;
  const leadType = LEAD_TYPES.includes(req.body.lead_type) ? req.body.lead_type : 'general';
  await createInquiry(settings, {
    type: type || 'inquiry',
    lead_type: leadType,
    source: inquirySource(req),
    attachment: req.file ? '/uploads/' + req.file.filename : null,
    attachment_name: req.file ? req.file.originalname : '',
    ref: quote.makeRef('JF'),
    name: v.name,
    company: String(req.body.company || '').trim(),
    country: String(req.body.country || '').trim(),
    email: v.email,
    phone: v.phone,
    quantity: String(req.body.quantity || '').trim(),
    message: v.message,
    product_id: product ? product.id : null,
    product_model: product ? product.model : '',
    product_name: product ? product.name : ''
  });
  flash(req, 'success', t(res.locals.lang, 'form.success'));
  res.redirect('/contact');
}

app.post('/inquiry', inquiryUpload.single('attachment'), (req, res) => handleInquiry(req, res, 'inquiry'));
app.post('/sample-request', (req, res) => handleInquiry(req, res, 'sample'));

// ---------- 订货清单（多款合并询盘）----------
// 买家在列表页和产品页把款加进清单，最后一次性提交。
// 这里重新按数据库的阶梯价算一遍金额，不采信浏览器的价格。
app.get('/order-list', (req, res) => {
  const settings = db.getSettings();
  const meta = {
    title: 'Your Order List | JOEFOX Watch Factory',
    meta_description: 'Review the watch models you selected and submit one combined quotation request.'
  };
  res.render('public/order-list', {
    layout: 'public/layout', page: 'order-list', path: req.path, meta,
    settings, footer: db.getFooter()
  });
});

app.post('/order-request', async (req, res) => {
  const settings = db.getSettings();
  const v = validateContact(req.body, { allowEmptyMessage: true });
  if (v.error) {
    flash(req, 'error', v.error);
    return res.redirect('/order-list');
  }
  let raw = [];
  try { raw = JSON.parse(req.body.items || '[]'); } catch (e) { raw = []; }
  const items = quote.normalizeItems(db.getProducts(), raw);
  if (!items.length) {
    flash(req, 'error', 'Your order list is empty — add at least one model first.');
    return res.redirect('/products');
  }
  const sum = quote.totals(items);
  const inquiry = await createInquiry(settings, {
    type: 'order',
    ref: quote.makeRef('JF'),
    name: v.name,
    company: String(req.body.company || '').trim(),
    country: String(req.body.country || '').trim(),
    email: v.email,
    phone: v.phone,
    quantity: sum.qty + ' pcs',
    message: v.message || 'Combined quotation request submitted from the order list.',
    items,
    total_qty: sum.qty,
    total_cny: sum.amount,
    product_id: items.length === 1 ? items[0].id : null,
    product_model: items.length === 1 ? items[0].model : items.length + ' models',
    product_name: '',
    source: String(req.body.source || 'order-list')
  });
  res.redirect('/quotation/' + inquiry.ref + '?new=1');
});

// 站内客服弹窗：异步提交，返回可直接打开的报价单地址
app.post('/api/inquiry', async (req, res) => {
  try {
    const settings = db.getSettings();
    const v = validateContact(req.body);
    if (v.error) return res.status(400).json({ ok: false, error: v.error });
    const product = req.body.product_id ? db.getProduct(req.body.product_id) : null;
    const inquiry = await createInquiry(settings, {
      type: 'chat',
      ref: quote.makeRef('JF'),
      name: v.name,
      company: '',
      country: String(req.body.country || '').trim(),
      email: v.email,
      phone: v.phone,
      quantity: '',
      message: v.message,
      product_id: product ? product.id : null,
      product_model: product ? product.model : '',
      product_name: product ? product.name : '',
      source: 'live-chat'
    });
    res.json({ ok: true, ref: inquiry.ref });
  } catch (e) {
    console.error('chat inquiry failed:', e.message);
    res.status(500).json({ ok: false, error: 'Could not save your message. Please try WhatsApp.' });
  }
});

// ---------- 报价单 / 形式发票（可打印、可另存 PDF）----------
// 报价单里每一行都要有图：老的 records 可能没存 image，这里按 id + 颜色补回来
function quotationItems(inquiry) {
  const raw = Array.isArray(inquiry.items) && inquiry.items.length
    ? inquiry.items
    : [{
        model: inquiry.product_model || 'Watch',
        name: inquiry.product_name || '',
        color: '—',
        qty: quote.parseQty(inquiry.quantity) || 0,
        unit: null,
        amount: null
      }];
  const products = db.getProducts();
  return raw.map(it => {
    // 老询盘没有 box 字段，这里补齐，报价单不会出现“undefined”
    const box = packaging.byKey(it.box);
    const base = Object.assign({}, it, {
      box: box.key,
      box_label: it.box_label || (box.key === 'none' ? '' : box.label)
    });
    if (base.image) return base;
    const p = products.find(x => x.id === it.id);
    if (!p) return base;
    const colors = Array.isArray(p.color_options) ? p.color_options : [];
    const picked = colors.find(c => (c.label || c.name) === it.color);
    return Object.assign({}, base, { image: (picked && picked.image) || p.image || '' });
  });
}

// 报价单渲染：前台（只读）和后台（可改价）共用一份模板，
// 这样“客户看到的”和“你改完打印的”长得一模一样。
function renderQuotation(req, res, inquiry, opts) {
  const settings = db.getSettings();
  const items = quotationItems(inquiry);
  const o = opts || {};
  res.render('public/quotation', {
    layout: false,
    inquiry, items, settings,
    trade: Object.assign({}, TRADE_DEFAULTS, settings.trade || {}),
    totals: quote.totals(items.filter(i => i.amount)),
    isNew: !!o.isNew,
    validityDays: 30,
    editable: !!o.editable,
    saved: !!o.saved,
    autoPrint: !!o.autoPrint
  });
}

app.get('/quotation/:ref', (req, res) => {
  const settings = db.getSettings();
  const inquiry = db.getInquiryByRef(req.params.ref);
  if (!inquiry) {
    return res.status(404).render('public/404', {
      layout: 'public/layout', page: '', path: req.path, settings,
      footer: db.getFooter(), meta: { title: 'Quotation Not Found', meta_description: '' }
    });
  }
  renderQuotation(req, res, inquiry, { isNew: req.query.new === '1' });
});

// ---------- 后台改价：Excel 里改完没好看的 PDF，就在这页改，改完直接打印 ----------
app.get('/admin/quotation/:ref', requireAuth, (req, res) => {
  const inquiry = db.getInquiryByRef(req.params.ref);
  if (!inquiry) return res.status(404).send('Quotation not found');
  renderQuotation(req, res, inquiry, {
    editable: true,
    saved: req.query.saved === '1',
    autoPrint: req.query.print === '1'
  });
});

app.post('/admin/quotation/:ref/prices', requireAuth, (req, res) => {
  const inquiry = db.getInquiryByRef(req.params.ref);
  if (!inquiry) return res.status(404).send('Quotation not found');
  const items = quotationItems(inquiry);
  const qty = [].concat(req.body.qty || []);
  const unit = [].concat(req.body.unit || []);
  const next = items.map((it, i) => {
    const q = Math.max(0, parseInt(qty[i], 10) || 0);
    const rawUnit = String(unit[i] == null ? '' : unit[i]).replace(/[^\d.]/g, '');
    const u = rawUnit === '' ? null : Math.max(0, Number(rawUnit));
    return Object.assign({}, it, {
      qty: q,
      unit: u,
      amount: u == null ? null : Math.round(u * q * 100) / 100
    });
  }).filter(it => it.qty > 0);

  const sum = quote.totals(next);
  db.updateInquiry(inquiry.id, {
    items: next,
    total_qty: sum.qty,
    total_cny: sum.amount,
    quantity: sum.qty + ' pcs',
    prices_edited_at: new Date().toISOString()
  });
  flash(req, 'success', 'Prices updated — the buyer’s link shows the new figures too.');
  res.redirect('/admin/quotation/' + inquiry.ref + '?saved=1' + (req.body.print === '1' ? '&print=1' : ''));
});

// 可改价的 Excel：单价列是数字，金额/合计是公式，客户或业务员改完自动重算
app.get('/quotation/:ref/excel', (req, res) => {
  const settings = db.getSettings();
  const inquiry = db.getInquiryByRef(req.params.ref);
  if (!inquiry) return res.status(404).send('Quotation not found');
  const items = quotationItems(inquiry);
  const buf = quotationFile.buildQuotationXlsx({
    inquiry,
    items,
    settings,
    trade: Object.assign({}, TRADE_DEFAULTS, settings.trade || {}),
    validityDays: 30
  });
  res.setHeader('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
  res.setHeader('Content-Disposition',
    `attachment; filename="JOEFOX-Quotation-${String(inquiry.ref || 'quote').replace(/[^\w-]/g, '')}.xlsx"`);
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('X-Robots-Tag', 'noindex, nofollow');
  res.send(buf);
});

// ---------- 新品 / 价格表订阅 ----------
app.post('/subscribe', (req, res) => {
  const email = String((req.body && req.body.email) || '').trim();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) {
    flash(req, 'error', 'Please enter a valid email address.');
    return res.redirect(req.headers.referer || '/');
  }
  db.addSubscriber({ email, source: String(req.body.source || 'footer') });
  flash(req, 'success', 'Thanks — we will send you the updated price list when new models are released.');
  res.redirect(req.headers.referer || '/');
});

// ===================== SEO: SITEMAP & ROBOTS =====================

app.get('/sitemap.xml', (req, res) => {
  const settings = db.getSettings();
  const base = (settings.site_url || '').replace(/\/$/, '');
  const today = new Date().toISOString().slice(0, 10);
  const img = (u) => !u ? '' : (/^https?:\/\//i.test(u) ? u : base + u);
  const heroImgs = db.getBanners().map(b => b.image).filter(u => u && !/\.svg$/i.test(u)).map(img);
  const factoryImgs = [db.getFactory().image, db.getFactory().photo]
    .filter(u => u && !/\.svg$/i.test(u)).map(img);

  const urls = [
    { url: '/', changefreq: 'weekly', priority: '1.0', lastmod: today, images: heroImgs.slice(0, 3) },
    { url: '/products', changefreq: 'weekly', priority: '0.9', lastmod: today },
    { url: '/products?series=dual-movement', changefreq: 'weekly', priority: '0.9', lastmod: today },
    { url: '/products?series=quartz', changefreq: 'weekly', priority: '0.8', lastmod: today },
    { url: '/products?category=student', changefreq: 'weekly', priority: '0.8', lastmod: today },
    { url: '/products?category=sport', changefreq: 'weekly', priority: '0.8', lastmod: today },
    { url: '/products?category=steel-business', changefreq: 'weekly', priority: '0.8', lastmod: today },
    { url: '/products?category=steel-casual', changefreq: 'weekly', priority: '0.8', lastmod: today },
    { url: '/our-factory', changefreq: 'monthly', priority: '0.8', lastmod: today, images: factoryImgs.slice(0, 3) },
    { url: '/oem-odm-service', changefreq: 'monthly', priority: '0.8', lastmod: today },
    { url: '/sample-request', changefreq: 'monthly', priority: '0.6', lastmod: today },
    { url: '/blog', changefreq: 'weekly', priority: '0.7', lastmod: today },
    { url: '/contact', changefreq: 'yearly', priority: '0.5', lastmod: today }
  ];
  db.getProducts().forEach(p => {
    const imgs = [p.image].concat(p.gallery || [])
      .filter(u => u && !/\.svg$/i.test(u)).slice(0, 3).map(img);
    urls.push({
      url: '/product/' + p.id, changefreq: 'monthly', priority: '0.7', lastmod: today,
      images: imgs, imageTitle: [p.model, p.name].filter(Boolean).join(' ')
    });
  });
  db.getPosts().forEach(p => {
    urls.push({
      url: '/blog/' + p.slug, changefreq: 'monthly', priority: '0.6',
      lastmod: String(p.created_at).slice(0, 10),
      images: p.image ? [img(p.image)] : [], imageTitle: p.title
    });
  });
  let xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
    + '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n';
  urls.forEach(p => {
    xml += `  <url><loc>${base}${p.url.replace(/&/g, '&amp;')}</loc><lastmod>${p.lastmod}</lastmod><changefreq>${p.changefreq}</changefreq><priority>${p.priority}</priority>`;
    (p.images || []).forEach(u => {
      xml += `<image:image><image:loc>${u.replace(/&/g, '&amp;')}</image:loc>`
        + (p.imageTitle ? `<image:title>${String(p.imageTitle).replace(/&/g, '&amp;').replace(/</g, '&lt;')}</image:title>` : '')
        + '</image:image>';
    });
    xml += '</url>\n';
  });
  xml += '</urlset>';
  res.header('Content-Type', 'application/xml');
  res.send(xml);
});

app.get('/robots.txt', (req, res) => {
  const base = (db.getSettings().site_url || '').replace(/\/$/, '');
  res.type('text/plain');
  res.send(`User-agent: *\nAllow: /\n\nSitemap: ${base}/sitemap.xml\n`);
});

// ===================== CATALOG DOWNLOAD =====================

app.get('/download-catalog', (req, res) => {
  const pdf = db.getSettings().catalog_pdf;
  const filePath = pdf ? path.join(__dirname, 'data', pdf.replace(/^\//, '')) : null;
  if (!pdf || !filePath || !fs.existsSync(filePath)) {
    flash(req, 'error', 'Catalog is not available yet. Please contact us for the latest product catalog.');
    return res.redirect('/contact');
  }
  res.download(filePath, 'JOEFOX-Product-Catalog.pdf');
});

// ===================== ADMIN AUTH =====================

app.get('/admin/login', (req, res) => {
  if (req.session.user) return res.redirect('/admin');
  res.render('admin/login', { layout: false, title: 'Admin Login' });
});

app.post('/admin/login', async (req, res) => {
  const { username, password } = req.body;
  const admin = db.getAdminUser();
  if (username === admin.username && await bcrypt.compare(password, admin.passwordHash)) {
    req.session.user = { username };
    flash(req, 'success', 'Welcome to JOEFOX CMS');
    return res.redirect('/admin');
  }
  flash(req, 'error', 'Invalid username or password');
  res.redirect('/admin/login');
});

app.get('/admin/logout', (req, res) => {
  req.session.destroy(() => res.redirect('/admin/login'));
});

// ===================== ADMIN DASHBOARD =====================

app.get('/admin', requireAuth, (req, res) => {
  const inquiries = db.getInquiries();
  res.render('admin/dashboard', {
    page: 'dashboard', title: 'Dashboard',
    stats: {
      products: db.getAllProducts().length,
      activeProducts: db.getProducts().length,
      inquiries: inquiries.length,
      newInquiries: inquiries.filter(q => q.status === 'new').length,
      samples: inquiries.filter(q => q.type === 'sample').length
    },
    recent: inquiries.slice(0, 5)
  });
});

// ===================== ANALYTICS (访客统计) =====================
app.get('/admin/analytics', requireAuth, (req, res) => {
  const visits = db.getVisits();
  const now = new Date();
  const dayKey = (d) => d.toISOString().slice(0, 10); // YYYY-MM-DD（UTC）

  // 近 30 天趋势（按天聚合，UTC）
  const trend = [];
  const dayMap = {};
  for (let i = 29; i >= 0; i--) {
    const d = new Date(now.getTime() - i * 86400000);
    const k = dayKey(d);
    dayMap[k] = { date: k, count: 0 };
  }
  visits.forEach(v => {
    const k = dayKey(new Date(v.time));
    if (dayMap[k]) dayMap[k].count++;
  });
  for (let i = 29; i >= 0; i--) {
    const k = dayKey(new Date(now.getTime() - i * 86400000));
    trend.push(dayMap[k]);
  }

  const todayK = dayKey(now);
  const yestK = dayKey(new Date(now.getTime() - 86400000));
  const today = visits.filter(v => dayKey(new Date(v.time)) === todayK).length;
  const yesterday = visits.filter(v => dayKey(new Date(v.time)) === yestK).length;

  // 博客浏览量排行（按 slug）
  const postViews = {};
  visits.forEach(v => { if (v.slug) postViews[v.slug] = (postViews[v.slug] || 0) + 1; });
  const posts = db.getAllPosts();
  const blogRows = Object.entries(postViews)
    .map(([slug, count]) => {
      const p = posts.find(x => x.slug === slug);
      return { slug, count, title: p ? p.title : slug };
    })
    .sort((a, b) => b.count - a.count);

  // 国家分布
  const countryMap = {};
  visits.forEach(v => {
    const c = (v.country || 'Unknown') || 'Unknown';
    countryMap[c] = (countryMap[c] || 0) + 1;
  });
  const countries = Object.entries(countryMap)
    .map(([name, count]) => ({ name, count }))
    .sort((a, b) => b.count - a.count);

  // 总访问、独立路径数
  const total = visits.length;
  const uniquePaths = new Set(visits.map(v => v.path)).size;

  res.render('admin/analytics', {
    page: 'analytics', title: 'Visitor Analytics',
    total, today, yesterday, uniquePaths,
    trend, blogRows, countries
  });
});

// ===================== SETTINGS =====================

app.get('/admin/settings', requireAuth, (req, res) => {
  res.render('admin/settings', { page: 'settings', title: 'Site Settings', settings: db.getSettings() });
});

app.post('/admin/settings', requireAuth, uploadMixed.fields([
  { name: 'logo_dark', maxCount: 1 },
  { name: 'logo_light', maxCount: 1 },
  { name: 'catalog_pdf', maxCount: 1 }
]), (req, res) => {
  const settings = db.getSettings();
  const updates = {
    site_title: req.body.site_title || settings.site_title,
    meta_description: req.body.meta_description || settings.meta_description,
    whatsapp: req.body.whatsapp || settings.whatsapp,
    email: req.body.email || settings.email,
    address: req.body.address || settings.address,
    site_url: req.body.site_url || settings.site_url,
    currency_default: req.body.currency_default || settings.currency_default,
    solid_band_sur: req.body.solid_band_sur === undefined ? (settings.solid_band_sur || 0) : (parseInt(req.body.solid_band_sur, 10) || 0),
    logo_invert: req.body.logo_invert === '1',
    // 在线客服：builtin = 站内弹窗；crisp / tawk 需要填对应的站点 ID
    chat_provider: req.body.chat_provider || settings.chat_provider || 'builtin',
    chat_id: req.body.chat_id !== undefined ? String(req.body.chat_id).trim() : (settings.chat_id || ''),
    smtp_host: req.body.smtp_host ?? settings.smtp_host,
    smtp_port: req.body.smtp_port ?? settings.smtp_port,
    smtp_user: req.body.smtp_user ?? settings.smtp_user,
    smtp_pass: req.body.smtp_pass || settings.smtp_pass,
    smtp_from: req.body.smtp_from ?? settings.smtp_from,
    smtp_secure: req.body.smtp_secure === '1' ? '1' : '0'
  };
  // 交易条款：留空即保留原值（首次保存用工厂默认口径），避免误清空产品页上的关键信息
  const _curTrade = Object.assign({}, TRADE_DEFAULTS, settings.trade || {});
  const _tradeVal = (k) => String(req.body['trade_' + k] || '').trim() || _curTrade[k];
  updates.trade = {
    pack_boxed: _tradeVal('pack_boxed'),
    pack_bulk: _tradeVal('pack_bulk'),
    pack_note: _tradeVal('pack_note'),
    sample_lead: _tradeVal('sample_lead'),
    bulk_lead: _tradeVal('bulk_lead'),
    bulk_note: _tradeVal('bulk_note'),
    ready_days: _tradeVal('ready_days'),
    ready_note: _tradeVal('ready_note'),
    payment: _tradeVal('payment'),
    certs: _tradeVal('certs')
  };
  if (req.files?.logo_dark) { deleteUpload(settings.logo_dark); updates.logo_dark = '/uploads/' + req.files.logo_dark[0].filename; }
  if (req.files?.logo_light) { deleteUpload(settings.logo_light); updates.logo_light = '/uploads/' + req.files.logo_light[0].filename; }
  if (req.files?.catalog_pdf) { deleteUpload(settings.catalog_pdf); updates.catalog_pdf = '/uploads/' + req.files.catalog_pdf[0].filename; }
  if (req.body.remove_catalog === '1') { deleteUpload(settings.catalog_pdf); updates.catalog_pdf = null; }
  // currency rates & symbols (CNY is the base)
  try {
    const rates = JSON.parse(req.body.currency_rates || '{}');
    const symbols = JSON.parse(req.body.currency_symbols || '{}');
    updates.currency_rates = { ...settings.currency_rates, ...rates };
    updates.currency_symbols = { ...settings.currency_symbols, ...symbols };
  } catch (e) { /* keep old rates on parse error */ }
  db.updateSettings(updates);
  flash(req, 'success', 'Settings updated');
  res.redirect('/admin/settings');
});

// ===================== BANNERS =====================

app.get('/admin/banners', requireAuth, (req, res) => {
  res.render('admin/banners', { page: 'banners', title: 'Home Banners', banners: db.getBanners() });
});

app.post('/admin/banners', requireAuth, upload.fields([
  { name: 'image_0', maxCount: 1 },
  { name: 'image_1', maxCount: 1 }
]), async (req, res) => {
  const existing = db.getBanners();
  const banners = [];
  for (let idx = 0; idx < existing.length; idx++) {
    const b = existing[idx];
    const key = `image_${idx}`;
    let image = b.image;
    if (req.files?.[key]) {
      // 轮播图是全屏大图：服务端压到限宽 + WebP，既传得上来又保持锐度
      const filename = await optimizeImage(req.files[key][0].path);
      image = '/uploads/' + filename;
      deleteUpload(b.image);
      deleteUpload(b.mobile_image);
    }
    // 手机用图：没有就现生成（老图也不用重新上传）
    const mobile = await ensureMobileVariant(image) || (image === b.image ? b.mobile_image : null);
    // 生成的是新规格（-mw）时，顺手清掉上一版竖裁图
    if (mobile && b.mobile_image && mobile !== b.mobile_image) deleteUpload(b.mobile_image);
    banners.push({
      ...b,
      title: req.body[`title_${idx}`] || b.title,
      subtitle: req.body[`subtitle_${idx}`] || b.subtitle,
      description: req.body[`description_${idx}`] || b.description,
      image,
      mobile_image: mobile,
      cta_text: req.body[`cta_text_${idx}`] || b.cta_text,
      cta_link: req.body[`cta_link_${idx}`] || b.cta_link,
      active: req.body[`active_${idx}`] === 'on'
    });
  }
  db.updateBanners(banners);
  flash(req, 'success', 'Banners updated');
  res.redirect('/admin/banners');
});

// ===================== FACTORY =====================

app.get('/admin/factory', requireAuth, (req, res) => {
  res.render('admin/factory', { page: 'factory', title: 'Our Factory', factory: db.getFactory() });
});

app.post('/admin/factory', requireAuth, upload.single('image'), (req, res) => {
  const factory = db.getFactory();
  const updates = {
    title: req.body.title || factory.title,
    subtitle: req.body.subtitle || factory.subtitle,
    content: req.body.content || factory.content,
    stats: [
      { value: req.body.stat_value_0 || factory.stats[0].value, label: req.body.stat_label_0 || factory.stats[0].label },
      { value: req.body.stat_value_1 || factory.stats[1].value, label: req.body.stat_label_1 || factory.stats[1].label },
      { value: req.body.stat_value_2 || factory.stats[2].value, label: req.body.stat_label_2 || factory.stats[2].label },
      { value: req.body.stat_value_3 || factory.stats[3].value, label: req.body.stat_label_3 || factory.stats[3].label }
    ]
  };
  if (req.file) { deleteUpload(factory.image); updates.image = '/uploads/' + req.file.filename; }
  db.updateFactory(updates);
  flash(req, 'success', 'Factory section updated');
  res.redirect('/admin/factory');
});

// ===================== OEM =====================

app.get('/admin/oem', requireAuth, (req, res) => {
  res.render('admin/oem', { page: 'oem', title: 'OEM & ODM Service', oem: db.getOEM() });
});

app.post('/admin/oem', requireAuth, upload.any(), (req, res) => {
  const oem = db.getOEM();
  const updates = {
    title: req.body.title || oem.title,
    subtitle: req.body.subtitle || oem.subtitle,
    content: req.body.content || oem.content,
    moq: req.body.moq || oem.moq,
    sample_lead: req.body.sample_lead || oem.sample_lead,
    mass_lead: req.body.mass_lead || oem.mass_lead,
    services: Array.from({ length: parseInt(req.body.service_count) || oem.services.length }, (_, i) => {
      const prev = oem.services[i] || {};
      const f = (req.files || []).find(x => x.fieldname === 'service_image_' + i);
      let image = prev.image;
      if (f) { if (prev.image) deleteUpload(prev.image); image = '/uploads/' + f.filename; }
      return {
        title: req.body['service_title_' + i] || prev.title || '',
        desc: req.body['service_desc_' + i] || prev.desc || '',
        image
      };
    })
  };
  const mainImg = (req.files || []).find(x => x.fieldname === 'image');
  if (mainImg) { deleteUpload(oem.image); updates.image = '/uploads/' + mainImg.filename; }
  db.updateOEM(updates);
  flash(req, 'success', 'OEM section updated');
  res.redirect('/admin/oem');
});

// ===================== PRODUCTS (extended B2B) =====================

app.get('/admin/products', requireAuth, (req, res) => {
  res.render('admin/products', {
    page: 'products', title: 'Product Catalog',
    products: db.getAllProducts(),
    // 只在点开某款时才渲染编辑表单，避免一次吐出几 MB 的 HTML
    editId: req.query.edit || null
  });
});

function parseProductBody(body, existing) {
  const tiers = [];
  for (let i = 0; i < 4; i++) {
    const qty = (body[`tier_qty_${i}`] || '').trim();
    const price = parseFloat(body[`tier_price_${i}`]);
    if (qty && !isNaN(price)) tiers.push({ qty, price });
  }
  const specs = {
    case_thickness: body.spec_thickness || '',
    case_diameter: body.spec_diameter || '',
    band_width: body.spec_band || '',
    weight: body.spec_weight || '',
    crystal: body.spec_crystal || 'Mineral Glass',
    case: body.spec_case || '',
    strap: body.spec_strap || ''
  };
  let colorOptions;
  const coRaw = body.color_options_json !== undefined ? body.color_options_json : body.color_options;
  if (coRaw !== undefined && coRaw !== '') {
    try { colorOptions = JSON.parse(coRaw); } catch (e) { colorOptions = null; }
  }
  // 后台复选框会先提交一个 hidden 0，勾选后再追加 1，所以这里要按数组或多值判断
  const _srRaw = body.stock_ready;
  const _isStock = Array.isArray(_srRaw)
    ? _srRaw.includes('1')
    : (_srRaw === '1' || _srRaw === 'on' || _srRaw === true);
  return {
    title: body.title ?? (existing ? existing.title : ''),
    name: body.name ?? (existing ? existing.name : ''),
    model: body.model ?? (existing ? existing.model : ''),
    series: body.series || (existing ? existing.series : 'dual-movement'),
    category: body.category !== undefined ? (body.category || '') : (existing ? (existing.category || '') : ''),
    movement: body.movement !== undefined ? body.movement : (existing ? (existing.movement || '') : ''),
    japanese_option: body.japanese_option !== undefined ? body.japanese_option : (existing ? (existing.japanese_option || '') : ''),
    moq_mono: body.moq_mono !== undefined ? body.moq_mono : (existing ? (existing.moq_mono || '') : ''),
    moq_mixed: body.moq_mixed !== undefined ? body.moq_mixed : (existing ? (existing.moq_mixed || '') : ''),
    colors: body.colors !== undefined ? (parseInt(body.colors) || 0) : (existing ? (existing.colors || 0) : 0),
    description: body.description !== undefined ? body.description : (existing ? (existing.description || '') : ''),
    features: body.features !== undefined
      ? (body.features || '').split('\n').map(s => s.trim()).filter(Boolean)
      : (existing ? (existing.features || []) : []),
    tiers,
    // spec_* 都没传时不覆盖 specs（API 同步场景）；管理后台表单永远会传
    specs: Object.keys(body).some(k => k.startsWith('spec_')) ? specs : (existing ? existing.specs : specs),
    gallery: body.gallery !== undefined
      ? (body.gallery || '').split('\n').map(s => s.trim()).filter(Boolean)
      : (existing ? (existing.gallery || []) : []),
    ...(Array.isArray(colorOptions) ? {
      color_options: colorOptions.map(o => ({
        ...o,
        sur: Number(o.sur) || 0,
        label: o.label || o.name || '',
        name: o.name || o.label || ''
      })),
      colors: colorOptions.length
    } : {}),
    ...(body.band_type !== undefined ? { band_type: body.band_type || 'steel' } : {}),
    ...(body.band_note !== undefined ? { band_note: body.band_note } : {}),
    // 供货方式：现货速发 vs 按单排产（打样 -> 大货）
    ...(body.stock_ready !== undefined ? { stock_ready: _isStock } : {}),
    ...(body.ready_days !== undefined ? { ready_days: String(body.ready_days).trim() } : {})
  };
}

// 把逐色上传 + 相册上传合并进字段
function mergeUploadedImages(fields, files) {
  const list = files || [];
  const main = list.find(f => f.fieldname === 'image');
  const galleryFiles = list.filter(f => f.fieldname === 'gallery_files').map(f => '/uploads/' + f.filename);
  if (galleryFiles.length) fields.gallery = (fields.gallery || []).concat(galleryFiles);
  const colors = Array.isArray(fields.color_options) ? fields.color_options.map(o => ({ ...o })) : null;
  list.filter(f => /^color_img_\d+$/.test(f.fieldname)).forEach(f => {
    const i = parseInt(f.fieldname.replace('color_img_', ''), 10);
    if (colors && colors[i]) colors[i].image = '/uploads/' + f.filename;
  });
  if (colors) { fields.color_options = colors; fields.colors = colors.length; }
  return { fields, main };
}

app.post('/admin/products/add', requireAuth, upload.any(), (req, res) => {
  const parsed = mergeUploadedImages(parseProductBody(req.body, null), req.files);
  const fields = parsed.fields;
  // 支持指定 ID（同步脚本恢复产品时保留原 URL）；仅接受安全的短横线小写串
  const customId = String(req.body.id || '').trim().toLowerCase();
  const bodyImg = String(req.body.image || '').trim();
  const imgOk = /^\/(uploads|assets)\/[\w\-./]+\.(jpe?g|png|gif|webp)$/i.test(bodyImg);
  const product = {
    ...fields,
    id: /^[a-z0-9][a-z0-9-]{1,30}$/.test(customId) ? customId : 'prod-' + Math.random().toString(36).slice(2, 8),
    image: parsed.main ? '/uploads/' + parsed.main.filename : (imgOk ? bodyImg : '/assets/placeholders/product.svg'),
    sort_order: parseInt(req.body.sort_order) || 999,
    active: true
  };
  db.addProduct(product);
  flash(req, 'success', 'Product added');
  res.redirect('/admin/products');
});

app.post('/admin/products/:id', requireAuth, upload.any(), (req, res) => {
  const existing = db.getProduct(req.params.id);
  if (!existing) { flash(req, 'error', 'Product not found'); return res.redirect('/admin/products'); }
  const parsed = mergeUploadedImages(parseProductBody(req.body, existing), req.files);
  const updates = {
    ...parsed.fields,
    // API 同步可直接传 image 路径（图片已先传到卷）；不带时不覆盖
    ...(req.body.image !== undefined ? { image: req.body.image || existing.image } : {}),
    sort_order: parseInt(req.body.sort_order) || existing.sort_order,
    // active 字段未提交（API 同步场景）时保留原值，避免整批误下架
    active: req.body.active === undefined ? (existing.active !== false) : (req.body.active === 'on')
  };
  if (parsed.main) {
    if (existing.image && existing.image.startsWith('/uploads/') && !existing.image.includes('/uploads/products/')) deleteUpload(existing.image);
    updates.image = '/uploads/' + parsed.main.filename;
  }
  db.updateProduct(req.params.id, updates);
  flash(req, 'success', 'Product updated');
  res.redirect('/admin/products');
});

// 轻量字段更新：只改供货方式（现货/排产），不经过 parseProductBody。
// 走主更新接口时必须带齐所有字段，否则 tiers/specs 会被当空值重建；批量改标志位用这个。
app.post('/admin/products/:id/flags', requireAuth, (req, res) => {
  const p = db.getProduct(req.params.id);
  if (!p) return res.status(404).json({ ok: false, error: 'Product not found' });
  const patch = {};
  if (req.body.stock_ready !== undefined) {
    const v = req.body.stock_ready;
    patch.stock_ready = (v === true || v === 1 || v === '1' || v === 'true' || v === 'on');
  }
  if (req.body.ready_days !== undefined) patch.ready_days = String(req.body.ready_days).trim();
  if (!Object.keys(patch).length) return res.status(400).json({ ok: false, error: 'Nothing to update' });
  const updated = db.updateProduct(p.id, patch);
  res.json({ ok: true, id: updated.id, stock_ready: !!updated.stock_ready, ready_days: updated.ready_days || null });
});

// 轻量字段更新：只改表带加价口径（band_sur / 逐色 sur），不经过 parseProductBody。
// 走主更新接口要么带齐 tiers 与完整 color_options，要么价格档会被清空；调价用这个。
app.post('/admin/products/:id/pricing', requireAuth, (req, res) => {
  const p = db.getProduct(req.params.id);
  if (!p) return res.status(404).json({ ok: false, error: 'Product not found' });
  const patch = {};
  if (req.body.band_sur !== undefined) patch.band_sur = parseInt(req.body.band_sur, 10) || 0;
  if (req.body.band_type !== undefined) patch.band_type = req.body.band_type || '';
  if (req.body.band_note !== undefined) patch.band_note = String(req.body.band_note);
  if (Array.isArray(req.body.color_sur)) {
    const cos = (p.color_options || []).map(c => ({ ...c }));
    let n = 0;
    for (const item of req.body.color_sur) {
      // 优先按 label 匹配：色板顺序会被前端重排，索引不可靠
      let i = -1;
      if (item.label !== undefined) {
        i = cos.findIndex(c => (c.label || c.name || '') === item.label);
      } else {
        i = parseInt(item.index, 10);
      }
      if (!Number.isInteger(i) || i < 0 || i >= cos.length) continue;
      cos[i].sur = Number(item.sur) || 0;
      n++;
    }
    if (n) patch.color_options = cos;
  }
  if (!Object.keys(patch).length) return res.status(400).json({ ok: false, error: 'Nothing to update' });
  const updated = db.updateProduct(p.id, patch);
  res.json({
    ok: true,
    id: updated.id,
    band_sur: updated.band_sur,
    color_options: (updated.color_options || []).map(c => ({ label: c.label, bc: c.bc, sur: c.sur }))
  });
});

app.post('/admin/products/:id/delete', requireAuth, (req, res) => {
  const product = db.getProduct(req.params.id);
  if (product && product.image && product.image.startsWith('/uploads/') && !product.image.includes('/uploads/products/')) {
    deleteUpload(product.image);
  }
  db.hardDeleteProduct(req.params.id);
  flash(req, 'success', 'Product deleted');
  res.redirect('/admin/products');
});

// ===================== IMAGE TOOLS (rotate / crop orientation) =====================

const sharp = require('sharp');

const IMAGE_ROOTS = [
  { root: path.join(__dirname, 'data', 'uploads'), urlBase: '/uploads/' },                     // persisted volume
  { root: path.join(__dirname, 'public', 'uploads', 'products'), urlBase: '/uploads/products/' } // seeded catalog
];

function listImageDirs() {
  const dirs = new Set();
  IMAGE_ROOTS.forEach(({ root }) => {
    const walk = (dir, rel) => {
      let entries = [];
      try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch (e) { return; }
      dirs.add(rel);
      entries.filter(e => e.isDirectory()).forEach(e => walk(path.join(dir, e.name), rel ? rel + '/' + e.name : e.name));
    };
    walk(root, '');
  });
  return [...dirs].sort();
}

function listImagesInDir(dir) {
  const out = [];
  IMAGE_ROOTS.forEach(({ root, urlBase }) => {
    const abs = path.resolve(root, dir || '');
    if (!abs.startsWith(root)) return;
    let entries = [];
    try { entries = fs.readdirSync(abs, { withFileTypes: true }); } catch (e) { return; }
    entries.filter(e => e.isFile() && /\.(jpe?g|png|webp|gif)$/i.test(e.name)).forEach(e => {
      out.push({ rel: dir ? dir + '/' + e.name : e.name, url: urlBase + (dir ? dir + '/' + e.name : e.name) });
    });
  });
  return out.sort((a, b) => a.rel.localeCompare(b.rel));
}

app.get('/admin/image-tools', requireAuth, (req, res) => {
  const dir = req.query.dir || '';
  const images = listImagesInDir(dir).map(im => ({ ...im, url: im.url + '?v=' + Date.now() }));
  res.render('admin/image-tools', {
    page: 'image-tools', title: 'Image Tools',
    dirs: listImageDirs(), currentDir: dir, images
  });
});

app.post('/admin/image-tools', requireAuth, async (req, res) => {
  const { img, rotate, crop } = req.body;
  const rel = String(img || '').replace(/\\/g, '/');
  let file = null;
  for (const { root } of IMAGE_ROOTS) {
    const abs = path.resolve(root, '.' + '/' + rel);
    if (abs.startsWith(root) && fs.existsSync(abs)) { file = abs; break; }
  }
  if (!file) { flash(req, 'error', 'Image not found: ' + rel); return res.redirect('/admin/image-tools'); }
  try {
    const rot = parseInt(rotate) || 0;
    const meta = await sharp(file).metadata();
    let width = meta.width, height = meta.height;
    if (rot === 90 || rot === 270) { const tmp = width; width = height; height = tmp; }
    let pipeline = sharp(file);
    if (rot) pipeline = pipeline.rotate(rot);
    const aspects = { 'square': 1, 'portrait': 3 / 4, 'landscape': 4 / 3, 'wide': 16 / 10 };
    if (crop && aspects[crop]) {
      const ar = aspects[crop];
      let tw, th;
      if (width / height > ar) { th = height; tw = Math.round(height * ar); }
      else { tw = width; th = Math.round(width / ar); }
      pipeline = pipeline.resize({ width: tw, height: th, fit: 'cover', position: 'centre' });
    }
    const buf = await pipeline.toBuffer();
    fs.writeFileSync(file, buf);
    flash(req, 'success', `Image updated (${rel}${rot ? ', rotated ' + rot + '°' : ''}${crop ? ', cropped ' + crop : ''})`);
    res.redirect('/admin/image-tools?dir=' + encodeURIComponent(req.body.dir || ''));
  } catch (e) {
    console.error('Image tools error:', e.message);
    flash(req, 'error', 'Failed to update image: ' + e.message);
    res.redirect('/admin/image-tools?dir=' + encodeURIComponent(req.body.dir || ''));
  }
});

// ===================== INQUIRIES =====================

app.get('/admin/inquiries', requireAuth, (req, res) => {
  const status = req.query.status || '';
  const all = db.getInquiries();
  let inquiries = all;
  if (status) inquiries = inquiries.filter(q => q.status === status);
  const counts = {
    all: all.length,
    new: all.filter(q => q.status === 'new').length,
    contacted: all.filter(q => q.status === 'contacted').length,
    quoted: all.filter(q => q.status === 'quoted').length,
    archived: all.filter(q => q.status === 'archived').length
  };
  res.render('admin/inquiries', { page: 'inquiries', title: 'Inquiries & Samples', inquiries, status, counts });
});

app.post('/admin/inquiries/:id', requireAuth, (req, res) => {
  const inquiry = db.getInquiry(req.params.id);
  if (!inquiry) { flash(req, 'error', 'Inquiry not found'); return res.redirect('/admin/inquiries'); }
  const notes = inquiry.notes || [];
  if (req.body.note && req.body.note.trim()) {
    notes.unshift({ text: req.body.note.trim(), at: new Date().toISOString() });
  }
  db.updateInquiry(req.params.id, {
    status: req.body.status || inquiry.status,
    notes
  });
  flash(req, 'success', 'Inquiry updated');
  res.redirect('/admin/inquiries');
});

app.post('/admin/inquiries/:id/delete', requireAuth, (req, res) => {
  db.deleteInquiry(req.params.id);
  flash(req, 'success', 'Inquiry deleted');
  res.redirect('/admin/inquiries');
});

// ===================== FACTORY PAGE CONTENT (editable) =====================

function setByPath(obj, pathStr, value) {
  const parts = pathStr.split('.');
  let cur = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    const k = parts[i];
    if (cur[k] === undefined || cur[k] === null) cur[k] = /^\d+$/.test(parts[i + 1]) ? [] : {};
    cur = cur[k];
  }
  cur[parts[parts.length - 1]] = value;
}

// Path-preserving upload into the persistent volume (bulk product image sync)
app.post('/admin/upload-image', requireAuth, upload.single('file'), (req, res) => {
  const rel = String(req.body.relpath || '').replace(/\\/g, '/').replace(/^\/+/, '').replace(/^uploads\//, '');
  if (!rel || rel.includes('..') || !/\.(jpe?g|png|gif|webp|ico|svg)$/i.test(rel)) {
    return res.status(400).json({ error: 'bad relpath' });
  }
  const dest = path.join(dataUploadsDir, rel);
  if (!dest.startsWith(dataUploadsDir)) return res.status(400).json({ error: 'bad relpath' });
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.copyFileSync(req.file.path, dest);
  fs.unlinkSync(req.file.path);
  res.json({ ok: true, path: '/uploads/' + rel });
});

app.get('/admin/factory-page', requireAuth, (req, res) => {
  res.render('admin/factory-page', { page: 'factory-page', title: 'Factory Page Content', fp: db.getFactoryPage() || {} });
});

app.post('/admin/factory-page', requireAuth, upload.any(), (req, res) => {
  let fp = db.getFactoryPage() || {};
  fp = JSON.parse(JSON.stringify(fp));
  Object.keys(req.body).forEach(k => {
    if (k.startsWith('f_')) setByPath(fp, k.slice(2), req.body[k]);
  });
  (req.files || []).forEach(f => {
    if (f.fieldname.startsWith('img_')) setByPath(fp, f.fieldname.slice(4), '/uploads/' + f.filename);
  });
  db.updateFactoryPage(fp);
  flash(req, 'success', 'Factory page content updated');
  res.redirect('/admin/factory-page');
});

// ===================== ADVANTAGES =====================

app.get('/admin/advantages', requireAuth, (req, res) => {
  res.render('admin/advantages', { page: 'advantages', title: 'Our Advantages', advantages: db.getAdvantages() });
});

// ---------- Blog admin ----------
app.get('/admin/blog', requireAuth, (req, res) => {
  res.render('admin/blog', { page: 'blog', title: 'Blog Posts', posts: db.getAllPosts(), editPost: null });
});

app.get('/admin/blog/new', requireAuth, (req, res) => {
  res.render('admin/blog', { page: 'blog', title: 'New Blog Post', posts: db.getAllPosts(), editPost: {} });
});

app.post('/admin/blog/add', requireAuth, upload.single('image'), (req, res) => {
  const slug = (req.body.slug || req.body.title || '').toLowerCase()
    .replace(/[^a-z0-9\u4e00-\u9fa5]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60) || ('post-' + Date.now());
  db.addPost({
    slug,
    title: req.body.title || 'Untitled',
    excerpt: req.body.excerpt || '',
    content: req.body.content || '',
    content_zh: req.body.content_zh || '',
    related: req.body.related ? String(req.body.related).split(',').map(x=>x.trim()).filter(Boolean) : [],
    image: req.file ? '/uploads/' + req.file.filename : (req.body.image || null),
    author: req.body.author || 'JOEFOX Team',
    category: (req.body.category || '').trim(),
    pinned: req.body.pinned === 'on'
  });
  flash(req, 'success', 'Blog post created');
  res.redirect('/admin/blog');
});

app.get('/admin/blog/:id', requireAuth, (req, res) => {
  const editPost = db.getPostById(req.params.id);
  if (!editPost) return res.redirect('/admin/blog');
  res.render('admin/blog', { page: 'blog', title: 'Edit Blog Post', posts: db.getAllPosts(), editPost });
});

// 只更新文章配图路径。整篇回写（POST /admin/blog/:id）需要带全部字段，
// 用脚本批量改图时容易把生产内容覆盖掉，所以单独开一个只改图的口子。
app.post('/admin/blog/:id/image', requireAuth, (req, res) => {
  const p = db.getPostById(req.params.id);
  if (!p) return res.status(404).json({ ok: false, error: 'Post not found' });
  const img = String(req.body.image || '').trim();
  if (!img) return res.status(400).json({ ok: false, error: 'image required' });
  if (img.includes('..') || !/^\/(uploads|assets)\/[\w\-./]+\.(jpe?g|png|gif|webp)$/i.test(img)) {
    return res.status(400).json({ ok: false, error: 'bad image path' });
  }
  const updated = db.updatePost(p.id, { image: img });
  res.json({ ok: true, id: updated.id, image: updated.image });
});

app.post('/admin/blog/:id', requireAuth, upload.single('image'), (req, res) => {
  const prev = db.getPostById(req.params.id);
  if (!prev) return res.redirect('/admin/blog');
  const updates = {
    title: req.body.title || prev.title,
    slug: (req.body.slug || prev.slug).trim(),
    excerpt: req.body.excerpt ?? prev.excerpt,
    content: req.body.content ?? prev.content,
    content_zh: req.body.content_zh ?? prev.content_zh,
    related: req.body.related !== undefined ? String(req.body.related).split(',').map(x=>x.trim()).filter(Boolean) : prev.related,
    author: req.body.author || prev.author,
    active: req.body.active === 'on'
  };
  // category / pinned 只在表单真的带了这两个字段时才覆盖，避免同步脚本把置顶清掉
  if (typeof req.body.category === 'string') updates.category = req.body.category.trim();
  if ('pinned_sent' in req.body || 'pinned' in req.body) updates.pinned = req.body.pinned === 'on';
  if (req.file) { deleteUpload(prev.image); updates.image = '/uploads/' + req.file.filename; }
  db.updatePost(req.params.id, updates);
  flash(req, 'success', 'Blog post updated');
  res.redirect('/admin/blog');
});

app.post('/admin/blog/:id/delete', requireAuth, (req, res) => {
  const prev = db.getPostById(req.params.id);
  if (prev && prev.image) deleteUpload(prev.image);
  db.deletePost(req.params.id);
  flash(req, 'success', 'Blog post deleted');
  res.redirect('/admin/blog');
});

app.post('/admin/advantages', requireAuth, (req, res) => {
  const advantages = db.getAdvantages().map((a, idx) => ({
    ...a,
    title: req.body[`title_${idx}`] || a.title,
    desc: req.body[`desc_${idx}`] || a.desc,
    sort_order: parseInt(req.body[`sort_${idx}`]) || a.sort_order
  }));
  db.updateAdvantages(advantages);
  flash(req, 'success', 'Advantages updated');
  res.redirect('/admin/advantages');
});

// ===================== PAGES (SEO META) =====================

app.get('/admin/pages', requireAuth, (req, res) => {
  res.render('admin/pages', { page: 'pages', title: 'SEO / Page Meta', pages: db.getPages() });
});

app.post('/admin/pages', requireAuth, (req, res) => {
  const keys = ['home', 'factory', 'oem', 'quartz', 'contact', 'dual', 'products', 'sample', 'blog'];
  const updates = {};
  keys.forEach(k => {
    if (req.body[`title_${k}`] !== undefined) {
      updates[k] = {
        title: req.body[`title_${k}`] || '',
        meta_description: req.body[`desc_${k}`] || ''
      };
    }
  });
  db.updatePages(updates);
  flash(req, 'success', 'Page SEO updated');
  res.redirect('/admin/pages');
});

// ===================== HIGHLIGHTS =====================

app.get('/admin/highlights', requireAuth, (req, res) => {
  res.render('admin/highlights', { page: 'highlights', title: 'Home Highlights', highlights: db.getHighlights() });
});

app.post('/admin/highlights', requireAuth, (req, res) => {
  const highlights = db.getHighlights().map((h, idx) => ({
    ...h,
    icon: req.body[`icon_${idx}`] || h.icon,
    title: req.body[`title_${idx}`] || h.title,
    desc: req.body[`desc_${idx}`] || h.desc,
    sort_order: parseInt(req.body[`sort_${idx}`]) || h.sort_order
  }));
  db.updateHighlights(highlights);
  flash(req, 'success', 'Highlights updated');
  res.redirect('/admin/highlights');
});

// ===================== CONTACT =====================

app.get('/admin/contact', requireAuth, (req, res) => {
  res.render('admin/contact', { page: 'contact', title: 'Contact Us', contact: db.getContact() });
});

app.post('/admin/contact', requireAuth, (req, res) => {
  db.updateContact({
    title: req.body.title,
    subtitle: req.body.subtitle,
    content: req.body.content
  });
  flash(req, 'success', 'Contact section updated');
  res.redirect('/admin/contact');
});

// ===================== ACCOUNT =====================

app.get('/admin/account', requireAuth, (req, res) => {
  res.render('admin/account', { page: 'account', title: 'Account Settings', settings: db.getSettings() });
});

app.post('/admin/account', requireAuth, async (req, res) => {
  const { username, password, password_confirm } = req.body;
  if (!username) {
    flash(req, 'error', 'Username is required');
    return res.redirect('/admin/account');
  }
  if (password) {
    if (password !== password_confirm) {
      flash(req, 'error', 'Passwords do not match');
      return res.redirect('/admin/account');
    }
    const hash = await bcrypt.hash(password, 10);
    db.updateAdminPassword(username, hash);
  } else {
    const settings = db.getSettings();
    db.updateAdminPassword(username, settings.admin_password_hash);
  }
  flash(req, 'success', 'Account updated');
  res.redirect('/admin/account');
});

// ===================== ERROR HANDLING =====================

app.use((req, res) => {
  if (req.path.startsWith('/admin')) return res.status(404).send('Not found');
  res.status(404).render('public/404', {
    layout: 'public/layout', path: req.path, settings: db.getSettings(),
    footer: db.getFooter(), meta: { title: t(req.session.lang || 'en', 'nf.title'), meta_description: '' }, page: ''
  });
});

app.use((err, req, res, next) => {
  console.error(err.stack);
  if (req.path.startsWith('/admin')) {
    flash(req, 'error', err.message || 'Something went wrong');
    return res.redirect(req.headers.referer || '/admin');
  }
  res.status(500).send('Server error');
});

app.listen(config.port, () => {
  console.log(`JOEFOX B2B site running at http://localhost:${config.port}`);
  console.log(`Admin panel at http://localhost:${config.port}/admin`);
});
