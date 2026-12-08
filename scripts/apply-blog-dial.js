#!/usr/bin/env node
/**
 * 把「表盘制造全流程」博客写进 data/db.json。
 * slug 已存在则更新，否则新增。
 * 用法：node scripts/apply-blog-dial.js [--dry]
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.dirname(__dirname);
const DB = path.join(ROOT, 'data/db.json');
const db = JSON.parse(fs.readFileSync(DB, 'utf8'));
if (!db.posts) db.posts = [];
const dry = process.argv.includes('--dry');
const now = new Date().toISOString();

const slug = 'how-a-watch-dial-is-made-from-drawing-to-production';

const title = 'How a Watch Dial Is Made: From Drawing to a Finished Piece';
const excerpt = 'A dial is built in six layers, not printed as one picture. How texture, colour, printing, lume and coating are controlled — and the spec lines that keep a batch from drifting.';
const category = 'Inside the Factory';

const content = fs.readFileSync(path.join(ROOT, 'blog-content/dial-manufacturing.html'), 'utf8').trim();

const content_zh = `一块手表，买家第一眼看的往往不是机芯，而是表盘。表盘决定了这块表「像多少钱」，也决定了它在货架上能不能被客人拿起来。

但表盘恰恰是外行最容易误判、也最容易被工厂「凑合」的一环。同一句「太阳纹表盘」，有人用进口铝片精车出均匀的放射光纹，有人用一张贴纸糊上去——两者隔着十条街的质感，成本也差着一个量级。

这篇文章讲清楚一件事：一块合格的表盘，从设计稿到装进表壳，中间要经过哪些工序，每一步的难点在哪，以及作为买家，你应该在采购单里写清楚哪些指标，才能保证拿到手的货和样品一致。

一、表盘不是「印一张图」：它是一层一层做出来的

很多买家以为表盘就是「一块铁片上印个字」。实际上，一块正经表盘是多层结构，从下往上是：
1. 基板（Dial Base）——黄铜或铝板，厚度和平整度决定表盘挺不挺、会不会翘；
2. 纹理层——太阳纹、拉丝纹、亚光、珠光，做在这一层；
3. 底色层——电泳或喷涂的底色；
4. 印刷/嵌字层——刻度、商标、文字，有丝网印刷和贴片（嵌字钉）两种做法；
5. 夜光层——夜光涂料的填充或印刷；
6. 表面处理与防护——透明保护漆，决定表盘耐刮、耐汗、耐老化。

买家不需要会做，但需要知道这六层都存在、每一层都可能偷工。这样你和工厂谈的时候，问得出「基板用什么材质」「夜光是什么料」，对方就知道你是内行，不敢糊弄。

二、工序拆解：一道一道走

1. 设计定稿与工程图纸
一切从确认图纸开始。这一步最容易出问题的是「看起来一样，做出来不一样」。所以定稿时必须落到三样东西：矢量工程图、Pantone 色号、打样确认单。设计稿是参考，工程图才是合同。

2. 冲压与基板成型
基板用模具冲压出形状、冲出日历窗口、表脚孔。考验的是模具精度和批量一致性——同一个模具冲一万片，窗口位置必须分毫不差。买家要关心的指标：表脚位置公差、窗口圆度、基板平整度。

3. 纹理处理：太阳纹、拉丝、亚光的门道
表盘的「高级感」七成来自纹理。太阳纹是「最容易贴纸冒充」的工艺之一——真太阳纹在光下有真实的立体流动感，贴纸是平的。可以要求工厂在样品上做「旋转验光」。

4. 颜色匹配与底色喷涂
我们用 Pantone 色卡比对。金属色尤其难，因为偏色会随光线角度变化。买家避坑：颜色一定要「对 Pantone 号」而不是「对形容词」。

5. 印刷与嵌字
表盘上的字有两条路：丝网印刷（适合复杂图案、成本低）和嵌字钉/贴片（立体感强、显高档，但人工成本高）。大多数中端表用「印刷为主、嵌字点缀」。买家要明确哪些是印的、哪些是贴的、贴片用什么胶——胶水不好，贴片几个月就掉。

6. 夜光工艺
关键在夜光材料：环保无辐射夜光粉是主流，老式含氚或放射性材料已被淘汰。买家要盯两个指标：亮度和余辉时长。好的夜光涂层初始亮度高、能持续发光数小时；差的「吸饱了光也暗、几分钟就没了」。

7. 表面防护与老化测试
最后一道是透明保护漆，加上耐汗、耐晒/紫外线老化、附着力测试。一块表盘要「耐用」，靠的就是这最后一层。

三、量产时最容易翻车的三个点

1. 颜色批差：打样对得上，量产第二批底色调偏了。解法：要求锁定油墨批次号、每批留样封存。
2. 贴片脱落：嵌字钉/贴片胶水不达标，海运几个月后掉。解法：合同里明确胶水标准，做跌落+高低温循环测试。
3. 夜光不均：夜光涂装靠人工，一块亮一块暗。解法：明确夜光验收标准，抽检加「暗室目视」这一项。

四、关于字面（印刷版）的费用

Logo 或刻度印刷的字面费用我们尽量简单：订单满 2000 只免字面费；不足 2000 只收 300 元字面费。其余按款式报价——表盘结构、颜色、夜光各有不同，不做一刀切。

五、给你的采购清单：表盘环节要写进合同的 6 条

1. 基板材质与厚度（黄铜/铝，厚度公差）；
2. 纹理类型与效果描述（太阳纹/拉丝/亚光，附参考样）；
3. Pantone 色号（底色、印刷色、Logo 色逐一编号）；
4. 印刷方式与贴片清单（哪些印、哪些贴、贴片胶水标准）；
5. 夜光材料与亮度/余辉要求（环保无辐射料，附暗室验收标准）；
6. 老化与附着力测试项（耐汗、耐晒、附着力）。

结语

表盘是手表「第一印象」的载体，也是最容易体现一个工厂工艺底子的地方。真正专业的工厂，敢把上面每一道工序、每一项测试摊开来给你看；而只会报低价的工厂，往往在这个环节含糊其辞。下次谈采购，不妨把这份清单拿出来问一问——对方能不能逐条接住，你心里就有数了。`;

const found = db.posts.find((p) => p.slug === slug);

if (found) {
  found.title = title;
  found.excerpt = excerpt;
  found.content = content;
  found.content_zh = content_zh;
  found.image = '/uploads/blog/blog-cover-dial-manufacturing.jpg';
  found.category = category;
  found.author = 'JOEFOX Team';
  found.active = true;
  found.updated_at = now;
  console.log('UPDATE', slug);
} else {
  db.posts.push({
    id: 'post-dial-manufacturing',
    slug,
    title,
    excerpt,
    content,
    content_zh,
    image: '/uploads/blog/blog-cover-dial-manufacturing.jpg',
    author: 'JOEFOX Team',
    category,
    pinned: false,
    related: ['oem-watch-manufacturing-process', 'how-to-choose-a-watch-manufacturer'],
    created_at: now,
    updated_at: now,
    active: true,
  });
  console.log('NEW', slug);
}

if (dry) {
  console.log('[dry] 未写盘');
} else {
  fs.writeFileSync(DB, JSON.stringify(db, null, 2), 'utf8');
  console.log('写入完成，posts 总数:', db.posts.length);
}
