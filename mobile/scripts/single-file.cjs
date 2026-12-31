// Turns the demo build (dist-demo/) into ONE html file that opens with a double click, with no server.
//   npm run build:preview   ->   dist-demo/Glenntek-app-preview.html
// Everything (code, styles, pictures, fonts) is written into the page. It uses made-up data only.
const fs = require('fs');
const path = require('path');

const dir = path.join(__dirname, '..', 'dist-demo');
const page = path.join(dir, 'index.html');
if (!fs.existsSync(page)) {
  console.error('dist-demo/index.html not found. Run "npm run build:demo" first.');
  process.exit(1);
}
let html = fs.readFileSync(page, 'utf8');
const read = (ref) => fs.readFileSync(path.join(dir, ref.replace(/^\.?\//, '')), 'utf8');
const mime = { '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.jpg': 'image/jpeg' };

// styles
html = html.replace(/<link rel="stylesheet"[^>]*href="([^"]+)"[^>]*>/g, (tag, href) => `<style>${read(href).replace(/<\/style/gi, '<\\/style')}</style>`);
// the page icon
html = html.replace(/<link rel="icon"[^>]*href="([^"]+)"[^>]*>/g, (tag, href) => {
  if (href.startsWith('data:')) return tag;
  const file = path.join(dir, href.replace(/^\.?\//, ''));
  return `<link rel="icon" href="data:${mime[path.extname(file)] || 'application/octet-stream'};base64,${fs.readFileSync(file).toString('base64')}">`;
});
html = html.replace(/<link rel="modulepreload"[^>]*>/g, '');
// code: one module, written into the page. "</script" inside the code would end the tag early, so it is escaped.
let scripts = 0;
html = html.replace(/<script type="module"[^>]*src="([^"]+)"[^>]*><\/script>/g, (tag, src) => {
  scripts += 1;
  return `<script type="module">${read(src).replace(/<\/script/gi, '<\\/script')}</script>`;
});

const assets = path.join(dir, 'assets');
const others = fs.existsSync(assets) ? fs.readdirSync(assets).filter((name) => /\.js$/.test(name)) : [];
if (scripts !== 1 || others.length !== 1) {
  console.error(`Expected one script in the demo build, found ${others.length} (${others.join(', ')}). The preview needs a single bundle.`);
  process.exit(1);
}
const left = html.match(/(?:src|href)="\.\/assets\/[^"]+"/g);
if (left) {
  console.error('Not everything could be written into the page:', left.join(', '));
  process.exit(1);
}
html = html.replace('<title>Glenntek</title>', '<title>Glenntek app, preview with made-up data</title>');
const out = path.join(dir, 'Glenntek-app-preview.html');
fs.writeFileSync(out, html);
console.log(`${path.relative(process.cwd(), out)}  ${(fs.statSync(out).size / 1024 / 1024).toFixed(2)} MB`);
