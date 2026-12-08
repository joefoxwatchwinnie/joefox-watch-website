#!/usr/bin/env node
/**
 * 四款纯钢带石英（Lancer / Fjordward / Tideward / Longshore）原本 band_sur=0，
 * 连黑、金、玫金、间金都不加价，等于白送电镀。老板定：这几款按 +8 收。
 *
 * 规则与全站一致：band_type=steel 时只有银/灰钢带免加价，其余色桶按本款 band_sur。
 *
 * 用法：node scripts/fix-quartz-band-surcharge.js [--dry]
 */
const fs = require('fs');
const path = require('path');
const DB = path.join(__dirname, '..', 'data', 'db.json');
const dry = process.argv.includes('--dry');

const TARGETS = {
  'qz-12087': 8, // Lancer
  'qz-12094': 8, // Fjordward
  'qz-12095': 8, // Tideward
  'qz-12097': 8  // Longshore
};
const FREE_BUCKETS = new Set(['silver', 'grey', 'gray']);

const db = JSON.parse(fs.readFileSync(DB, 'utf8'));
let prodCount = 0;
let colorCount = 0;

for (const p of db.products || []) {
  const sur = TARGETS[p.id];
  if (sur === undefined) continue;
  const before = Number(p.band_sur) || 0;
  p.band_sur = sur;
  let n = 0;
  for (const c of p.color_options || []) {
    if (FREE_BUCKETS.has(String(c.bc || '').toLowerCase())) {
      if (Number(c.sur) !== 0) { c.sur = 0; n++; }
      continue;
    }
    if (Number(c.sur) !== sur) { c.sur = sur; n++; }
  }
  console.log(`${p.id} ${p.name}: band_sur ${before} -> ${sur}，改色 ${n} 个`);
  prodCount++;
  colorCount += n;
}

console.log(`共 ${prodCount} 款 / ${colorCount} 个配色`);
if (!dry) {
  fs.writeFileSync(DB, JSON.stringify(db, null, 2) + '\n');
  console.log('已写入', DB);
} else {
  console.log('dry-run，未写入');
}
