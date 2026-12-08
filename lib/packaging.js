// 包装（盒子）选项 —— 全站唯一一份。
//
// 为什么单独放一个文件：产品页要给买家选、清单页要能改、报价单和 Excel 要印出来。
// 三处如果各写一份文案，改一次就有一处漏掉。
//
// 加价规则（2026-11-17 老板确认，人民币/只）：
//   大方盒 +3、大圆盒 +3、小方盒 +3、小圆盒 +2，无盒子 0。
// 盒子加价按“每只”计，进单价，因此阶梯价旁边会写 “+¥3 box”，
// 客户看到的分项和合计能对上。
// 装箱数：带盒子一律 100 只/箱（老板口径），无盒子按散装 200 只/箱。
//
// 加价不要在前端写死：lib/quote.js（服务端重算）和 layout.ejs 的
// window.JOEFOX（清单小计）都从这里生成的 BOX_SUR 表取值。
// 图片是老板给的原图，等比缩放后直接用，不做裁剪。

const BOXES = [
  {
    key: 'none',
    label: 'No box',
    short: 'No box',
    sur: 0,
    image: '',
    carton: 'bulk',
    note: 'Poly bag only — packed 200 pcs per carton. Lowest cost.'
  },
  {
    key: 'square-large',
    label: 'Large square box',
    short: 'Large square',
    sur: 3,
    image: '/img/packaging/square-large.jpg',
    carton: '100 pcs / carton',
    note: 'Large square metal tin with foam insert — holds the watch and a spare strap. 100 pcs per carton.'
  },
  {
    key: 'round-large',
    label: 'Large round box',
    short: 'Large round',
    sur: 3,
    image: '/img/packaging/round-large.jpg',
    carton: '100 pcs / carton',
    note: 'Large round metal tin with clear-window lid and foam cushion. 100 pcs per carton.'
  },
  {
    key: 'square-small',
    label: 'Small square box',
    short: 'Small square',
    sur: 3,
    image: '/img/packaging/square-small.jpg',
    carton: '100 pcs / carton',
    note: 'Small square metal tin with foam insert — compact single-watch packing. 100 pcs per carton.'
  },
  {
    key: 'round-small',
    label: 'Small round box',
    short: 'Small round',
    sur: 2,
    image: '/img/packaging/round-small.jpg',
    carton: '100 pcs / carton',
    note: 'Small round metal tin with foam cushion — the lightest gift-box option. 100 pcs per carton.'
  }
];

const DEFAULT = 'none';

// key -> 每只加价，给前端脚本直接吃
const BOX_SUR = BOXES.reduce((acc, b) => { acc[b.key] = b.sur; return acc; }, {});

function byKey(key) {
  return BOXES.find(b => b.key === String(key || '')) || BOXES[0];
}

function surOf(key) {
  return byKey(key).sur || 0;
}

// 'none' 返回空串：报价单上没选盒子就不要多一行废话
function labelOf(key) {
  const b = byKey(key);
  return b.key === 'none' ? '' : b.label;
}

module.exports = { BOXES, DEFAULT, BOX_SUR, byKey, surOf, labelOf };
