const multer = require('multer');
const path = require('path');
const fs = require('fs');
const { v4: uuidv4 } = require('uuid');
const sharp = require('sharp');
const config = require('../config');

const uploadDir = path.join(__dirname, '..', config.uploadDir);
fs.mkdirSync(uploadDir, { recursive: true });

const storage = multer.diskStorage({
  destination: (req, file, cb) => cb(null, uploadDir),
  filename: (req, file, cb) => {
    const ext = path.extname(file.originalname).toLowerCase();
    const name = uuidv4() + ext;
    cb(null, name);
  }
});

function fileFilter(req, file, cb) {
  const allowed = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
  if (allowed.includes(file.mimetype)) cb(null, true);
  else cb(new Error('Only image files (jpg, png, gif, webp) are allowed'));
}

function pdfFilter(req, file, cb) {
  if (file.mimetype === 'application/pdf') cb(null, true);
  else cb(new Error('Only PDF files are allowed for the catalog'));
}

const upload = multer({
  storage,
  fileFilter,
  limits: { fileSize: config.maxFileSize }
});

const pdfUpload = multer({
  storage,
  fileFilter: pdfFilter,
  limits: { fileSize: 25 * 1024 * 1024 } // 25 MB
});

// Accepts both images and PDFs — used by the settings form (logos + catalog)
function mixedFilter(req, file, cb) {
  const allowed = ['image/jpeg', 'image/png', 'image/gif', 'image/webp', 'application/pdf'];
  if (allowed.includes(file.mimetype)) cb(null, true);
  else cb(new Error('Only image (jpg, png, gif, webp) or PDF files are allowed'));
}

const uploadMixed = multer({
  storage,
  fileFilter: mixedFilter,
  limits: { fileSize: 25 * 1024 * 1024 } // 25 MB
});

// 询盘附件：OEM 客户要传矢量 logo（AI/EPS/SVG）、图纸（PDF/PSD）或打包的参考资料（ZIP），
// 按 MIME 判断不可靠，直接按扩展名放行；上限 10MB。
const inquiryExts = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.pdf', '.svg', '.ai', '.eps', '.psd', '.zip'];
function inquiryFilter(req, file, cb) {
  const ext = path.extname(file.originalname || '').toLowerCase();
  if (inquiryExts.includes(ext)) cb(null, true);
  else cb(new Error('Unsupported file type. Please upload images, PDF, AI, EPS, PSD or ZIP files.'));
}

const inquiryUpload = multer({
  storage,
  fileFilter: inquiryFilter,
  limits: { fileSize: 10 * 1024 * 1024 } // 10 MB
});

function deleteUpload(relPath) {
  if (!relPath) return;
  const filePath = path.join(uploadDir, path.basename(relPath));
  if (fs.existsSync(filePath)) {
    try { fs.unlinkSync(filePath); } catch (e) { console.error('Failed to delete upload:', e.message); }
  }
}

// 大图（首页轮播）上传后统一转 WebP 并限宽。
// 老板原话：“说我文件太大了，不大又不清晰”——原图直接传会被 5MB 挡住，
// 自己压又糊，所以交给服务端一次做对：限宽 → WebP 高质量 → 体积小且锐。
async function optimizeImage(absPath, { maxWidth = 2560, quality = 87 } = {}) {
  try {
    const before = fs.statSync(absPath).size;
    const meta = await sharp(absPath, { failOn: 'none' }).metadata();
    let pipe = sharp(absPath, { failOn: 'none' }).rotate();
    if (meta.width && meta.width > maxWidth) {
      pipe = pipe.resize({ width: maxWidth, withoutEnlargement: true });
    }
    const base = absPath.replace(/\.[^.]+$/, '');
    const tmp = base + '.__opt.webp';
    await pipe.webp({ quality, effort: 4 }).toFile(tmp);
    const after = fs.statSync(tmp).size;
    // 原图已经很小、再压反而更大（或几乎没省）→ 保留原图，避免二次压缩掉画质
    if (after >= before * 0.92) {
      fs.unlinkSync(tmp);
      return path.basename(absPath);
    }
    fs.unlinkSync(absPath);
    const out = base + '.webp';
    fs.renameSync(tmp, out);
    return path.basename(out);
  } catch (e) {
    console.error('optimizeImage failed:', e.message);
    return path.basename(absPath);
  }
}

// 手机端用的图：不裁剪，只按宽度缩到 1080 再转 WebP。
// 竖版裁切会把画面放大到只看得见一个表盘（又糊又别扭），手机端现在改成
// “上图下文”，整幅横图铺在上面，两个表都在，字放到下面的黑色区。
async function ensureMobileVariant(relPath) {
  if (!relPath || !/^\/uploads\//.test(relPath)) return null;
  const abs = path.join(uploadDir, path.basename(relPath));
  if (!fs.existsSync(abs)) return null;
  const out = abs.replace(/\.[^.]+$/, '') + '-mw.webp';
  if (fs.existsSync(out)) return '/uploads/' + path.basename(out);
  try {
    await sharp(abs, { failOn: 'none' }).rotate()
      .resize({ width: 1080, withoutEnlargement: true })
      .webp({ quality: 86, effort: 4 })
      .toFile(out);
    return '/uploads/' + path.basename(out);
  } catch (e) {
    console.error('mobile variant failed:', e.message);
    return null;
  }
}

module.exports = { upload, pdfUpload, uploadMixed, inquiryUpload, deleteUpload, optimizeImage, ensureMobileVariant };

