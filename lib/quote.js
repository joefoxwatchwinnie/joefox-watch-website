// 阶梯价 / 订货清单的共用计算逻辑。
//
// 价格一律以 CNY 存储（后台录入的就是人民币），展示时再按会话汇率换算。
// 前端 layout.ejs 里有一份等价实现（window.JOEFOX），改这里的规则时两边要同步改，
// 否则会出现“清单里算的小计”和“后台看到的金额”不一致。

const packaging = require('./packaging');

// "100" / "1000+" / "100-299" -> 起始数量
function tierQty(tier) {
  const n = parseInt(String((tier && tier.qty) || '').replace(/[^\d]/g, ''), 10);
  return isFinite(n) ? n : 0;
}

// 按数量取单价：取“起始数量 <= qty”的最高一档；不足最低档时按最低档价
function unitPriceAt(tiers, qty) {
  const list = (tiers || []).slice().sort((a, b) => tierQty(a) - tierQty(b));
  if (!list.length) return null;
  const q = Number(qty) || 0;
  let price = Number(list[0].price) || 0;
  list.forEach(t => {
    if (q >= tierQty(t)) price = Number(t.price) || price;
  });
  return price;
}

// 下一档提示：距离更便宜的档位还差多少只（用于“再加 100 只可降到 ¥25”）
function nextTier(tiers, qty) {
  const list = (tiers || []).slice().sort((a, b) => tierQty(a) - tierQty(b));
  const q = Number(qty) || 0;
  const cur = unitPriceAt(list, q);
  const next = list.find(t => tierQty(t) > q && Number(t.price) < cur);
  if (!next) return null;
  return { need: tierQty(next) - q, qty: tierQty(next), price: Number(next.price) };
}

// 单只价 = 阶梯价 + 该颜色的镀层/表带加价
function itemUnitPrice(product, qty, surcharge) {
  const base = unitPriceAt(product.tiers, qty);
  if (base == null) return null;
  return base + (Number(surcharge) || 0);
}

// 把前端提交的条目规范化：只信任 id / qty / color / box，价格全部在服务端重算，
// 避免有人改 localStorage 里的数字就拿到一份便宜报价单。
function normalizeItems(products, rawItems) {
  const out = [];
  (Array.isArray(rawItems) ? rawItems : []).slice(0, 60).forEach(raw => {
    if (!raw || !raw.id) return;
    const p = products.find(x => x.id === String(raw.id));
    if (!p) return;
    const colors = Array.isArray(p.color_options) ? p.color_options : [];
    const colorName = String(raw.color || '').trim();
    const picked = colors.find(c => (c.label || c.name) === colorName);
    const sur = picked ? (Number(picked.sur) || 0) : 0;
    const qty = Math.max(0, parseInt(raw.qty, 10) || 0);
    if (!qty) return;
    const box = packaging.byKey(raw.box);
    const boxSur = Number(box.sur) || 0;
    // 单价 = 阶梯价 + 颜色加价 + 盒子加价（盒子按只计，不按箱计）
    const unit = itemUnitPrice(p, qty, sur + boxSur);
    if (unit == null) return;
    out.push({
      id: p.id,
      model: p.model || '',
      name: p.name || '',
      // 报价单要放客户选的那个颜色的图，选不到才退回主图
      image: (picked && picked.image) || p.image || '',
      color: picked ? (picked.label || picked.name) : (colorName || '—'),
      // 包装：存 key + 当时的中文标签快照，选项以后改了老报价单也不会变
      box: box.key,
      box_label: box.key === 'none' ? '' : box.label,
      box_sur: boxSur,
      qty,
      sur,
      unit,
      amount: unit * qty
    });
  });
  return out;
}

// "500 pcs" -> 500
function parseQty(v) {
  const n = parseInt(String(v || '').replace(/[^\d]/g, ''), 10);
  return isFinite(n) ? n : 0;
}

function totals(items) {
  return (items || []).reduce((acc, it) => ({
    qty: acc.qty + it.qty,
    amount: acc.amount + it.amount
  }), { qty: 0, amount: 0 });
}

// 报价单号：JF + 年月 + 4 位随机码，例如 JF2611-K7Q2。
// 同时作为 /quotation/:ref 的地址，避免用自增号被人遍历。
function makeRef(prefix) {
  const d = new Date();
  const ym = String(d.getFullYear()).slice(2) + String(d.getMonth() + 1).padStart(2, '0');
  const alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let code = '';
  for (let i = 0; i < 4; i++) code += alphabet[Math.floor(Math.random() * alphabet.length)];
  return (prefix || 'JF') + ym + '-' + code;
}

module.exports = { tierQty, parseQty, unitPriceAt, nextTier, itemUnitPrice, normalizeItems, totals, makeRef };
