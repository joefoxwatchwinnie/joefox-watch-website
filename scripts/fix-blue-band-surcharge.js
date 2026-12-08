#!/usr/bin/env node
/**
 * 蓝色钢带同样需要电镀，按本款 band_sur 收取加价（与黑/金/玫金/间金同档）。
 * 只动 band_type=steel 且 bc=blue 的配色；"银带蓝面"（bc=silver）保持 0。
 * 用法：node scripts/fix-blue-band-surcharge.js [--dry]
 */
const fs = require('fs');
const path = require('path');
const DB = path.join(__dirname, '..', 'data', 'db.json');
const dry = process.argv.includes('--dry');

const db = JSON.parse(fs.readFileSync(DB, 'utf8'));
let changed = 0;
const byProduct = [];

for (const p of db.products || []) {
  if ((p.band_type || '') !== 'steel') continue;
  const sur = Number(p.band_sur) || 0;
  if (!sur) {
    if ((p.color_options || []).some(c => c.bc === 'blue')) {
      console.log('  SKIP', p.id, 'band_sur=0，需要先定该款加价基线');
    }
    continue;
  }
  let n = 0;
  for (const c of p.color_options || []) {
    if (c.bc !== 'blue') continue;
    if (Number(c.sur) === sur) continue;
    c.sur = sur;
    n++; changed++;
  }
  if (n) byProduct.push(`${p.id}(${sur})×${n}`);
}

console.log('蓝色钢带配色改价:', changed, '个，涉及', byProduct.length, '款');
if (!dry) {
  fs.writeFileSync(DB, JSON.stringify(db, null, 2) + '\n');
  console.log('已写入', DB);
} else {
  console.log('dry-run，未写入');
}
