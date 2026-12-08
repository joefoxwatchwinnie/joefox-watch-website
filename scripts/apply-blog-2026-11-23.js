#!/usr/bin/env node
/**
 * 把 blog-content/ 下的 5 篇英文博客写进 data/db.json。
 * 已存在的 slug 只更新 title / excerpt / content / image / active / updated_at，
 * created_at、id、author 保持原样；新 slug 自动补一条。
 *
 * 用法： node scripts/apply-blog-2026-11-23.js [--dry]
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.dirname(__dirname);
const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'blog-content/manifest.json'), 'utf8'));
const DB = path.join(ROOT, 'data/db.json');
const db = JSON.parse(fs.readFileSync(DB, 'utf8'));

if (!db.posts) db.posts = [];
const dry = process.argv.includes('--dry');
const now = new Date().toISOString();

manifest.posts.forEach((entry) => {
  const html = fs.readFileSync(path.join(ROOT, 'blog-content', entry.html), 'utf8').trim();
  const words = html.replace(/<[^>]+>/g, ' ').split(/\s+/).filter(Boolean).length;
  const found = db.posts.find((p) => p.slug === entry.slug);

  if (found) {
    Object.assign(found, {
      title: entry.title,
      excerpt: entry.excerpt,
      content: html,
      image: entry.image || found.image,
      category: entry.category ?? found.category ?? '',
      pinned: entry.pinned === undefined ? !!found.pinned : !!entry.pinned,
      active: entry.active !== false,
      updated_at: now,
    });
    console.log(`UPDATE ${entry.slug}  (${words} words)`);
  } else {
    db.posts.push({
      id: 'post-' + entry.slug.split('-').slice(0, 3).join('-'),
      slug: entry.slug,
      title: entry.title,
      excerpt: entry.excerpt,
      content: html,
      image: entry.image || null,
      author: 'JOEFOX Team',
      category: entry.category || '',
      pinned: !!entry.pinned,
      created_at: entry.created_at || now,
      updated_at: now,
      active: entry.active !== false,
    });
    console.log(`NEW    ${entry.slug}  (${words} words)`);
  }
});

// 重复 slug 自检
const seen = new Set();
db.posts.forEach((p) => {
  if (seen.has(p.slug)) console.error('DUPLICATE SLUG:', p.slug);
  seen.add(p.slug);
});
db.posts.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

if (dry) {
  console.log('\n--dry: 未写入');
} else {
  fs.copyFileSync(DB, DB + '.bak-' + Date.now());
  fs.writeFileSync(DB, JSON.stringify(db, null, 2) + '\n');
  console.log('\n写入 data/db.json，共', db.posts.length, '篇');
}
