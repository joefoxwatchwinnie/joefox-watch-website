// 报价单导出为 Excel（可改价）。
//
// 设计目的：客户拿到的不该是一张不能动的 PDF。单价列是可编辑的数字，
// 金额和合计用公式（=数量*单价、=SUM），改价后总额自动重算，业务员拿去
// 改价、加款、报 FOB/CIF 都不用重新做表。
//
// 列：A # / B Model / C Colour / D Packaging / E Qty / F Unit price / G Amount

const xlsx = require('./xlsx');

const S = xlsx.S;

function money(n) {
  return Number(n) || 0;
}

// [label, value] 两列信息行（后面补空单元格，保证是 7 列）
function infoRow(label, value) {
  return [
    { v: label, s: S.BOLD },
    { v: value },
    null, null, null, null, null
  ];
}

function buildQuotationXlsx({ inquiry, items, trade, settings, validityDays }) {
  const rows = [];
  const merges = [];
  const created = String(inquiry.created_at || new Date().toISOString()).slice(0, 10);
  const validUntil = new Date(new Date(inquiry.created_at || Date.now()).getTime() + (validityDays || 30) * 864e5)
    .toISOString().slice(0, 10);
  const list = (items || []).filter(i => i && (i.qty || i.unit != null));

  const push = (cells, opt) => {
    rows.push(opt ? Object.assign({ cells }, opt) : cells);
    return rows.length;
  };

  // ---------- 抬头 ----------
  push([{ v: 'JOEFOX WATCH FACTORY', s: S.HEADER }, null, null, null, null, null, null]);
  merges.push('A1:G1');
  push([{ v: 'Wholesale watch manufacturer · Guangzhou, China', s: S.BOLD }]);
  push([]);

  // ---------- 单据信息 ----------
  push(infoRow('Quotation ref', inquiry.ref || ''));
  push(infoRow('Date', created));
  push(infoRow('Valid until', validUntil + ` (${validityDays || 30} days)`));
  push(infoRow('Buyer', inquiry.company || inquiry.name || ''));
  push(infoRow('Attention', [inquiry.name, inquiry.country].filter(Boolean).join(' · ')));
  push(infoRow('Contact', [inquiry.email, inquiry.phone].filter(Boolean).join(' · ')));
  push([]);

  // ---------- 明细表 ----------
  push([
    { v: '#', s: S.HEADER },
    { v: 'Model', s: S.HEADER },
    { v: 'Colour', s: S.HEADER },
    { v: 'Packaging', s: S.HEADER },
    { v: 'Qty (pcs)', s: S.HEADER },
    { v: 'Unit price (CNY)', s: S.HEADER },
    { v: 'Amount (CNY)', s: S.HEADER }
  ]);

  const first = rows.length + 1;
  list.forEach((it, i) => {
    const r = rows.length + 1;
    push([
      { v: i + 1, t: 'n' },
      { v: [it.model, it.name].filter(Boolean).join(' — ') },
      { v: it.color || '—' },
      { v: it.box_label || 'No box' },
      { v: money(it.qty), t: 'n' },
      { v: it.unit != null ? Math.round(money(it.unit) * 100) / 100 : null, t: 'n', s: S.MONEY },
      { f: `E${r}*F${r}`, v: Math.round(money(it.qty) * money(it.unit) * 100) / 100, t: 'f', s: S.MONEY }
    ]);
  });
  const last = rows.length;

  if (!list.length) {
    push([{ v: 'No models listed — please add items to your order list.', s: S.WRAP }]);
  }

  // ---------- 合计 ----------
  push([]);
  push([
    null, null, null,
    { v: 'Total quantity', s: S.BOLD },
    { f: `SUM(E${first}:E${last})`, v: list.reduce((a, i) => a + (Number(i.qty) || 0), 0), t: 'f' },
    null, null
  ]);
  push([
    null, null, null,
    { v: 'Total amount (CNY)', s: S.BOLD },
    null, null,
    {
      f: `SUM(G${first}:G${last})`,
      v: Math.round(list.reduce((a, i) => a + (Number(i.qty) || 0) * (Number(i.unit) || 0), 0) * 100) / 100,
      t: 'f',
      s: S.BOLD_MONEY
    }
  ]);

  const totalRow = rows.length; // 上面刚推入的合计行（1 基行号）
  const usdRate = (settings.currency_rates && settings.currency_rates.USD > 0) ? settings.currency_rates.USD : 0.14;
  const totalCny = list.reduce((a, i) => a + (Number(i.qty) || 0) * (Number(i.unit) || 0), 0);
  push([
    null, null, null,
    { v: '≈ Reference in USD', s: S.BOLD },
    null, null,
    { f: `G${totalRow}*${usdRate}`, v: Math.round(totalCny * usdRate * 100) / 100, t: 'f' }
  ]);

  // ---------- 贸易条款 ----------
  push([]);
  push([{ v: 'TRADE TERMS', s: S.BOLD }]);
  push(infoRow('Price basis', 'FOB Guangzhou / Shenzhen'));
  push(infoRow('Packing', `With gift box: ${trade.pack_boxed}; bulk: ${trade.pack_bulk}`));
  push(infoRow('Lead time', `${trade.sample_lead} for sampling; bulk ${String(trade.bulk_lead || '').toLowerCase()}`));
  push(infoRow('Payment', trade.payment || ''));
  push(infoRow('Certification', trade.certs || ''));
  push(infoRow('Validity', `${validityDays || 30} days from the date above`));

  // ---------- 说明（改价提示） ----------
  push([]);
  push([{ v: 'HOW TO USE THIS FILE', s: S.BOLD }]);
  push([{
    v: 'The Unit price column is editable. Change a unit price and the Amount and Total recalculate automatically. '
      + 'You can also add rows, change quantities, or delete models you no longer need.',
    s: S.WRAP
  }]);
  merges.push(`A${rows.length}:G${rows.length}`);
  push([{
    v: 'Prices are indicative and exclude shipping, insurance and import duties. '
      + 'Final price, colour splits, logo/packaging cost and freight must be confirmed with our sales team '
      + `on WhatsApp ${settings.whatsapp || ''} before payment. Quotation ref: ${inquiry.ref || ''}.`,
    s: S.WRAP
  }]);
  merges.push(`A${rows.length}:G${rows.length}`);
  push([{
    v: 'Quote in CNY (RMB) — this is the binding currency. The USD line is a reference only, converted at '
      + `1 CNY = ${usdRate} USD. Export invoicing in USD / EUR is available on request at the rate of the contract date.`,
    s: S.WRAP
  }]);
  merges.push(`A${rows.length}:G${rows.length}`);

  // ---------- 签字 ----------
  push([]);
  push([{ v: 'For JOEFOX Watch Co., Ltd.', s: S.BOLD }]);
  push([{ v: 'Signature / stamp: ______________________' }]);
  push([]);
  push([{ v: 'Buyer confirmation (signature / stamp): ______________________', s: S.BOLD }]);
  push([]);
  push([{ v: `${settings.email || ''} · WhatsApp ${settings.whatsapp || ''} · ${inquiry.ref || ''}` }]);

  return xlsx.build({
    sheetName: 'Quotation',
    cols: [{ w: 6 }, { w: 26 }, { w: 17 }, { w: 22 }, { w: 11 }, { w: 16 }, { w: 16 }],
    merges,
    rows
  });
}

module.exports = { buildQuotationXlsx };
