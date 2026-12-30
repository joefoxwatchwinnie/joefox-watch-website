const fs = require('fs');
const path = require('path');
const bcrypt = require('bcryptjs');
const { v4: uuidv4 } = require('uuid');
const config = require('../config');

const DB_PATH = path.join(__dirname, '..', 'data', 'db.json');

function getDefaultData() {
  const hash = bcrypt.hashSync(config.admin.defaultPassword, 10);
  return {
    settings: {
      site_title: 'JOEFOX Watch Factory',
      meta_description: 'JOEFOX is a professional watch manufacturer in China offering quartz watch wholesale and OEM/ODM custom manufacturing service.',
      logo_dark: null,
      logo_light: null,
      logo_invert: true,
      whatsapp: '+86 15360561168',
      email: 'joefoxwatch.winnie@gmail.com',
      address: 'GUANGZHOU GUANGDONG CHINA',
      site_url: 'https://www.joefoxwatch.com',
      catalog_pdf: null,
      admin_username: config.admin.defaultUsername,
      admin_password_hash: hash
    },
    banners: [
      {
        id: 'banner-1',
        title: 'Quartz Watches Bulk Wholesale',
        subtitle: '石英手表批量批发',
        description: 'Premium quartz timepieces for global distributors, retailers and gift brands. Factory-direct pricing with reliable volume supply.',
        image: '/assets/placeholders/banner-1.svg',
        cta_text: 'Inquire Now',
        cta_link: '/contact',
        sort_order: 1,
        active: true
      },
      {
        id: 'banner-2',
        title: 'Watch OEM & ODM Custom Manufacturing Service',
        subtitle: '手表 OEM&ODM 定制代工服务',
        description: 'Custom dials, logo engraving, appearance modification and full private-label solutions backed by our Guangzhou factory — company est. 2009, JOEFOX brand since 2011.',
        image: '/assets/placeholders/banner-2.svg',
        cta_text: 'Inquire Now',
        cta_link: '/oem-odm-service',
        sort_order: 2,
        active: true
      }
    ],
    factory: {
      title: 'Our Factory',
      subtitle: 'Trusted Quality, Direct From Our Factory',
      content: 'JOEFOX designs and manufactures watches in our own facilities in Guangzhou, China. We serve global importers, wholesalers, retailers and brand distributors with stable supply, strict quality control and flexible OEM/ODM programs.',
      image: '/assets/placeholders/factory.svg',
      stats: [
        { value: '17+', label: 'Years Experience' },
        { value: '200K+', label: 'Annual Output' },
        { value: '80+', label: 'Team Members' },
        { value: '2,400m²', label: 'Facility' }
      ]
    },
    oem: {
      title: 'OEM & ODM Service',
      subtitle: 'Your Brand, Our Factory',
      content: 'Custom dial, Logo printing, color matching & dial texture customization.',
      moq: '300 pcs',
      sample_lead: '30 days',
      mass_lead: '20-30 days',
      image: null,
      services: [
        { title: 'Custom Dial', desc: 'Logo printing, color matching and dial texture customization.' },
        { title: 'Logo Engraving', desc: 'Case back, buckle and crown laser engraving with your brand.' },
        { title: 'Appearance Modification', desc: 'Case shape, strap material, hands and indexes adjustment.' },
        { title: 'Private Label Packaging', desc: 'Custom boxes, pouches and instruction manuals under your brand.' }
      ]
    },
    products: [
      {
        id: 'prod-1',
        title: 'Minimalist Quartz Dress Watch',
        model: 'JF-Q001',
        movement: 'Japanese Quartz',
        moq: '100 pcs',
        description: 'Slim case, clean dial, leather strap option. Ideal for corporate gifts and retail programs.',
        image: '/assets/placeholders/product.svg',
        sort_order: 1,
        active: true
      },
      {
        id: 'prod-2',
        title: 'Stainless Steel Business Watch',
        model: 'JF-Q002',
        movement: 'Japanese Quartz',
        moq: '100 pcs',
        description: 'Brushed steel case and bracelet, sapphire-coated glass, water-resistant construction.',
        image: '/assets/placeholders/product.svg',
        sort_order: 2,
        active: true
      },
      {
        id: 'prod-3',
        title: 'Chronograph Sport Watch',
        model: 'JF-Q003',
        movement: 'Japanese Quartz',
        moq: '100 pcs',
        description: 'Multi-function chronograph dial with date window and steel or leather strap options.',
        image: '/assets/placeholders/product.svg',
        sort_order: 3,
        active: true
      },
      {
        id: 'prod-4',
        title: 'Dual Display Casual Watch',
        model: 'JF-Q004',
        movement: 'Japanese Quartz',
        moq: '100 pcs',
        description: 'Analog-digital dual display with alarm and backlight, suitable for outdoor and youth markets.',
        image: '/assets/placeholders/product.svg',
        sort_order: 4,
        active: true
      }
    ],
    advantages: [
      { id: 'adv-1', title: 'Watch Manufacturing Since 2009', desc: 'Deep expertise from movement sourcing to final assembly and export.', sort_order: 1 },
      { id: 'adv-2', title: 'Fast Sample Production Within 30 Days', desc: 'Bulk order lead time 20-30 days, keeping your time-to-market short.', sort_order: 2 },
      { id: 'adv-3', title: 'Strict Multi-stage Quality Inspection', desc: 'Incoming, in-process and final QC ensure every unit meets export standards.', sort_order: 3 },
      { id: 'adv-4', title: 'Stable Supply of Japanese Movements', desc: 'Reliable sourcing of proven Japanese movements for accuracy and longevity.', sort_order: 4 },
      { id: 'adv-5', title: 'One-stop Professional OEM Solution', desc: 'Design, sampling, production and logistics handled by a single team.', sort_order: 5 }
    ],
    pages: {
      home: { title: 'JOEFOX Watch Factory | Quartz Watch Wholesale & OEM/ODM', meta_description: 'JOEFOX is a China-based watch manufacturer offering quartz watch bulk wholesale and OEM/ODM custom manufacturing for global importers, wholesalers and retailers.' },
      factory: { title: 'Our Factory | JOEFOX Watch Manufacturer in China', meta_description: 'JOEFOX watch factory in Guangzhou — company est. 2009, JOEFOX brand since 2011, watchmaking trade since 1990. Integrated production, strict quality control and reliable bulk delivery.' },
      oem: { title: 'OEM & ODM Service | Custom Watch Manufacturing - JOEFOX', meta_description: 'Private label watch manufacturing: custom dial, logo engraving, MOQ 300 pcs, 7-day sampling and 15-20 days mass production lead time.' },
      quartz: { title: 'Quartz Watches Wholesale | JOEFOX B2B Catalog', meta_description: 'Wholesale quartz watches for global distributors and retailers. Japanese movement, IP68 waterproof, OEM/ODM supported.' },
      contact: { title: 'Contact Us | JOEFOX Watch Factory', meta_description: 'Get catalog, quotation and sample information via WhatsApp or email. Start your watch wholesale or OEM project with JOEFOX.' }
    },
    highlights: [
      { id: 'hl-1', icon: 'shipping', title: 'FOB Guangzhou Delivery', desc: "Goods delivered to your own or nominated forwarder's warehouse in Guangzhou. We can also recommend trusted freight agents — overseas shipping is quoted separately per actual order.", sort_order: 1 },
      { id: 'hl-2', icon: 'water', title: 'IP68 Water Resistant', desc: '30m waterproof, suitable for daily shower and swimming', sort_order: 2 },
      { id: 'hl-3', icon: 'movement', title: 'Japanese Quartz Movement', desc: 'Precise timekeeping, battery life lasts 2-3 years, stable performance', sort_order: 3 }
    ],
    contact: {
      title: 'Contact Us',
      subtitle: 'Start Cooperation With Us',
      content: 'Get catalog, quotation and sample information via WhatsApp or email quickly.'
    },
    footer: {
      copyright: '© 2026 JOEFOX Watch Co., Ltd. All rights reserved.'
    }
  };
}

function ensureDb() {
  if (!fs.existsSync(DB_PATH)) {
    const dir = path.dirname(DB_PATH);
    fs.mkdirSync(dir, { recursive: true });
    const data = getDefaultData();
    // First run (fresh volume): hydrate catalog & site content from bundled seed
    const seedPath = path.join(__dirname, 'seed-data.json');
    if (fs.existsSync(seedPath)) {
      try {
        const seed = JSON.parse(fs.readFileSync(seedPath, 'utf8'));
        ['products', 'pages', 'highlights', 'advantages', 'factory_page', 'oem', 'banners', 'contact', 'footer']
          .forEach(k => { if (seed[k] !== undefined) data[k] = seed[k]; });
        if (seed.settings) data.settings = Object.assign(data.settings, seed.settings);
      } catch (e) {
        console.error('[db] seed load failed:', e.message);
      }
    }
    fs.writeFileSync(DB_PATH, JSON.stringify(data, null, 2));
  }
}

function read() {
  ensureDb();
  return JSON.parse(fs.readFileSync(DB_PATH, 'utf8'));
}

function write(data) {
  fs.mkdirSync(path.dirname(DB_PATH), { recursive: true });
  fs.writeFileSync(DB_PATH, JSON.stringify(data, null, 2));
}

function update(fn) {
  const data = read();
  const result = fn(data);
  write(data);
  return result !== undefined ? result : data;
}

module.exports = {
  update,
  // Settings
  getSettings() { return read().settings; },
  updateSettings(settings) {
    return update(data => {
      data.settings = { ...data.settings, ...settings };
      return data.settings;
    });
  },

  // Banners
  getBanners() { return read().banners; },
  updateBanners(banners) {
    return update(data => {
      data.banners = banners;
      return data.banners;
    });
  },

  // Factory
  getFactory() { return read().factory; },
  updateFactory(factory) {
    return update(data => {
      data.factory = { ...data.factory, ...factory };
      return data.factory;
    });
  },

  // 中文镜像数据（contact_zh / oem_zh / factory_page_zh），供中文会话深度合并
  getZh(key) { const d = read(); return d[key] || null; },
  setZh(key, value) {
    return update(data => { data[key] = value; return data[key]; });
  },

  // Factory Page (rich editable content for /our-factory)
  getFactoryPage() {
    const d = read();
    return d.factory_page || null;
  },
  updateFactoryPage(page) {
    return update(data => {
      data.factory_page = page;
      return data.factory_page;
    });
  },

  // OEM
  getOEM() { return read().oem; },
  updateOEM(oem) {
    return update(data => {
      data.oem = { ...data.oem, ...oem };
      return data.oem;
    });
  },

  // Products
  getProducts() { return read().products.filter(p => p.active).sort((a,b) => a.sort_order - b.sort_order); },
  getAllProducts() { return read().products.sort((a,b) => a.sort_order - b.sort_order); },
  getProduct(id) { return read().products.find(p => p.id === id); },
  addProduct(product) {
    return update(data => {
      // 支持指定 ID（同步恢复产品时保留原 URL）；否则自动生成
      const _pid = String(product.id || '').trim().toLowerCase();
      const id = /^[a-z0-9][a-z0-9-]{1,30}$/.test(_pid) ? _pid : 'prod-' + uuidv4().split('-')[0];
      const newProduct = {
        id,
        title: product.title || 'New Watch',
        name: product.name || '',
        model: product.model || '',
        series: product.series || 'quartz',
        movement: product.movement || '',
        japanese_option: product.japanese_option || '',
        moq_mono: product.moq_mono || '100',
        moq_mixed: product.moq_mixed || '',
        colors: product.colors || 0,
        description: product.description || '',
        features: product.features || [],
        tiers: product.tiers || [],
        specs: product.specs || {},
        gallery: product.gallery || [],
        color_options: Array.isArray(product.color_options) ? product.color_options : [],
        category: product.category || '',
        band_type: product.band_type || '',
        band_note: product.band_note || '',
        image: product.image || '/assets/placeholders/product.svg',
        sort_order: product.sort_order || data.products.length + 1,
        active: true
      };
      data.products.push(newProduct);
      return newProduct;
    });
  },
  updateProduct(id, updates) {
    return update(data => {
      const idx = data.products.findIndex(p => p.id === id);
      if (idx === -1) return null;
      data.products[idx] = { ...data.products[idx], ...updates };
      return data.products[idx];
    });
  },
  deleteProduct(id) {
    return update(data => {
      const idx = data.products.findIndex(p => p.id === id);
      if (idx === -1) return false;
      data.products[idx].active = false;
      return true;
    });
  },
  hardDeleteProduct(id) {
    return update(data => {
      const idx = data.products.findIndex(p => p.id === id);
      if (idx === -1) return false;
      data.products.splice(idx, 1);
      return true;
    });
  },

  // Advantages
  getAdvantages() { return read().advantages.sort((a,b) => a.sort_order - b.sort_order); },
  updateAdvantages(advantages) {
    return update(data => {
      data.advantages = advantages;
      return data.advantages;
    });
  },

  // Pages (per-page SEO meta)
  getPages() { return read().pages; },
  getPage(key) { return read().pages[key] || { title: 'JOEFOX', meta_description: '' }; },
  updatePages(pages) {
    return update(data => {
      data.pages = { ...data.pages, ...pages };
      return data.pages;
    });
  },

  // Highlights (home 4-column core advantages)
  getHighlights() { return read().highlights.sort((a,b) => a.sort_order - b.sort_order); },
  updateHighlights(highlights) {
    return update(data => {
      data.highlights = highlights;
      return data.highlights;
    });
  },

  // Contact
  getContact() { return read().contact; },
  updateContact(contact) {
    return update(data => {
      data.contact = { ...data.contact, ...contact };
      return data.contact;
    });
  },

  // Footer
  getFooter() { return read().footer; },
  updateFooter(footer) {
    return update(data => {
      data.footer = { ...data.footer, ...footer };
      return data.footer;
    });
  },

  // Auth
  getAdminUser() { return { username: read().settings.admin_username, passwordHash: read().settings.admin_password_hash }; },
  updateAdminPassword(username, passwordHash) {
    return update(data => {
      data.settings.admin_username = username;
      data.settings.admin_password_hash = passwordHash;
      return true;
    });
  },

  // Inquiries (B2B inquiry / sample request archive)
  getInquiries() { return read().inquiries || []; },
  getInquiry(id) { return (read().inquiries || []).find(q => q.id === id); },
  // 报价单是按 ref 公开访问的（客户手里那条链接），所以单独查
  getInquiryByRef(ref) {
    return (read().inquiries || []).find(q => q.ref && q.ref === String(ref).toUpperCase());
  },
  addInquiry(inq) {
    return update(data => {
      if (!data.inquiries) data.inquiries = [];
      const item = { id: 'inq-' + uuidv4().split('-')[0], status: 'new', created_at: new Date().toISOString(), ...inq };
      data.inquiries.unshift(item);
      return item;
    });
  },
  updateInquiry(id, updates) {
    return update(data => {
      const idx = (data.inquiries || []).findIndex(q => q.id === id);
      if (idx === -1) return null;
      data.inquiries[idx] = { ...data.inquiries[idx], ...updates };
      return data.inquiries[idx];
    });
  },
  deleteInquiry(id) {
    return update(data => {
      data.inquiries = (data.inquiries || []).filter(q => q.id !== id);
      return true;
    });
  },

  // Newsletter / price-list subscribers
  getSubscribers() { return read().subscribers || []; },
  addSubscriber(entry) {
    return update(data => {
      if (!data.subscribers) data.subscribers = [];
      const email = String(entry.email || '').trim().toLowerCase();
      if (!email) return null;
      const exists = data.subscribers.find(s => s.email === email);
      if (exists) {
        exists.last_at = new Date().toISOString();
        return exists;
      }
      const item = {
        id: 'sub-' + uuidv4().split('-')[0],
        email,
        source: entry.source || 'footer',
        created_at: new Date().toISOString()
      };
      data.subscribers.unshift(item);
      return item;
    });
  },

  // Blog posts
  getPosts() {
    // 置顶的永远在最前，其余按发布时间倒序
    return (read().posts || []).filter(p => p.active)
      .sort((a, b) => (b.pinned ? 1 : 0) - (a.pinned ? 1 : 0)
        || new Date(b.created_at) - new Date(a.created_at));
  },
  getAllPosts() {
    return (read().posts || []).slice()
      .sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
  },
  getPost(slug) { return (read().posts || []).find(p => p.slug === slug && p.active); },
  getPostById(id) { return (read().posts || []).find(p => p.id === id); },
  addPost(post) {
    return update(data => {
      if (!data.posts) data.posts = [];
      const item = {
        id: 'post-' + uuidv4().split('-')[0],
        slug: post.slug || ('post-' + Date.now()),
        title: post.title || 'Untitled',
        excerpt: post.excerpt || '',
        content: post.content || '',
        content_zh: post.content_zh || '',
        related: post.related || [],
        image: post.image || null,
        author: post.author || 'JOEFOX Team',
        category: post.category || '',
        pinned: !!post.pinned,
        created_at: post.created_at || new Date().toISOString(),
        active: post.active !== false
      };
      data.posts.unshift(item);
      return item;
    });
  },
  updatePost(id, updates) {
    return update(data => {
      const idx = (data.posts || []).findIndex(p => p.id === id);
      if (idx === -1) return null;
      data.posts[idx] = { ...data.posts[idx], ...updates };
      return data.posts[idx];
    });
  },
  deletePost(id) {
    return update(data => {
      data.posts = (data.posts || []).filter(p => p.id !== id);
      return true;
    });
  },

  // ---------- Analytics (访客统计) ----------
  // 记录每次页面访问；只保留最近 90 天，避免 db.json 无限膨胀。
  trackVisit(entry) {
    return update(data => {
      if (!data.analytics) data.analytics = { visits: [] };
      const cutoff = Date.now() - 90 * 24 * 3600 * 1000;
      data.analytics.visits = (data.analytics.visits || []).filter(v => v.time >= cutoff);
      data.analytics.visits.push({
        time: Date.now(),
        path: String(entry.path || '').slice(0, 200),
        slug: String(entry.slug || '').slice(0, 120),
        country: String(entry.country || '').slice(0, 8),
        referer: String(entry.referer || '').slice(0, 300)
      });
      // 防爆：超过 50000 条丢弃最老的
      if (data.analytics.visits.length > 50000) {
        data.analytics.visits = data.analytics.visits.slice(-50000);
      }
      return data.analytics.visits.length;
    });
  },
  getVisits() {
    return (read().analytics && read().analytics.visits) || [];
  },
  getAnalytics() { return read().analytics || { visits: [] }; },

  // Raw
  getRaw() { return read(); }
};
