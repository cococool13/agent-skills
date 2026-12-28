#!/usr/bin/env node
// Measure and photograph a site's type at 390 and 1440 px, with fonts delayed 400 ms.
// node audit.mjs --out DIR [--start "npm start"] [--base http://127.0.0.1:4100] PAGE...
// With no PAGE it opens / and follows its links and nav buttons (first 8). PAGE is a path; "/>Settings" opens /
// and clicks Settings. PORT is set to the base's port.
import {createRequire} from 'node:module';
import {execFileSync, spawn} from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const args = process.argv.slice(2);
const opt = (name, fallback) => {
  const i = args.indexOf('--' + name);
  return i < 0 ? fallback : args.splice(i, 2)[1];
};
const out = path.resolve(opt('out', 'type-audit'));
const start = opt('start');
const base = opt('base', `http://127.0.0.1:${process.env.PORT || 4100}`);
let pages = args;

// The project's own Playwright, else one kept in a cache so the project stays untouched.
const cached = path.join(os.homedir(), '.cache/type-audit');
const load = () => {
  for (const dir of [process.cwd(), cached]) for (const name of ['playwright-core', 'playwright', '@playwright/test'])
    try { return createRequire(dir + '/')(name).chromium; } catch {}
};
if (!load()) execFileSync('npm', ['i', '--silent', '--prefix', cached, 'playwright-core']);
const chromium = load();
const launch = async () => {
  try { return await chromium.launch(); } catch (error) {
    const cache = path.join(os.homedir(), 'Library/Caches/ms-playwright');
    const shells = fs.existsSync(cache) ? fs.globSync(cache + '/chromium_headless_shell-*/*/{chrome-,}headless{-,_}shell').sort() : [];
    if (!shells.length) throw error;
    return chromium.launch({executablePath: shells.at(-1)});
  }
};

const up = () => fetch(base).then(() => true, () => false);
let server;
const stop = () => { if (server) try { process.kill(-server.pid); } catch {} };
process.on('exit', stop);
if (start) {
  if (await up()) { console.error(`${base} is already in use; pick another port with --base`); process.exit(2); }
  server = spawn('sh', ['-c', start], {detached: true, stdio: 'ignore', env: {...process.env, PORT: new URL(base).port}});
}
for (let i = 0; i < 150 && !(await up()); i++) await new Promise(r => setTimeout(r, 100));
if (!(await up())) { console.error(`Nothing answers at ${base}`); process.exit(2); }

// Runs in the page.
async function measure() {
  const all = [], notes = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  const label = e => `<${e.tagName.toLowerCase()}> "${(e.textContent || e.placeholder || '').trim().replace(/\s+/g, ' ').slice(0, 28)}"`;
  while (walker.nextNode()) {
    const e = walker.currentNode.parentElement;
    if (walker.currentNode.data.trim() && e.checkVisibility() && !/^(SCRIPT|STYLE)$/.test(e.tagName)) seen.add(e);
  }
  for (const e of [...seen, ...document.querySelectorAll('input,select,textarea')]) {
    const s = getComputedStyle(e), range = document.createRange();
    range.selectNodeContents(e);
    const tops = [...range.getClientRects()].map(r => r.bottom).sort((a, b) => a - b);
    const size = parseFloat(s.fontSize), text = (e.textContent || '').trim();
    const line = parseFloat(s.lineHeight) / size || 1.2;
    const lines = tops.filter((t, i) => !i || t - tops[i - 1] > size / 2).length || 1;
    all.push({e, size, line, lines, weight: s.fontWeight, text, box: e.getBoundingClientRect(), s});
  }
  const say = (rule, t, value) => notes.push([rule, `${label(t.e)} ${value}`]);
  for (const t of all) {
    const field = /^(INPUT|SELECT|TEXTAREA)$/.test(t.e.tagName), heading = /^H[1-6]$/.test(t.e.tagName);
    if (field && t.size < 16 && !/checkbox|radio|range/.test(t.e.type)) say('field under 16px', t, t.size);
    if (t.size < 12) say('under 12px', t, t.size);
    if (!heading && t.lines > 2 && t.text.length / t.lines > 75) say('measure over 75 characters', t, Math.round(t.text.length / t.lines));
    if (t.size >= 26 && t.line > 1.25) say('large text too loose', t, t.line.toFixed(2));
    if (t.size < 20 && t.lines > 2 && (t.line < 1.4 || t.line > 1.7)) say('body line height outside 1.4-1.7', t, t.line.toFixed(2));
    if (t.s.textTransform === 'uppercase' && parseFloat(t.s.letterSpacing) / t.size > 0.05) say('wide-tracked caps', t, t.size);
    if (!heading && t.size < 24 && t.e.tagName !== 'A' && /^[$€£]?[\d.,:]+%?$/.test(t.text) && !/tabular/.test(t.s.fontVariantNumeric) && !/tnum/.test(t.s.fontFeatureSettings) && !/mono/i.test(t.s.fontFamily)) say('digits not tabular', t, '');
    if (t.e.clientWidth > 2 && t.e.scrollWidth > t.e.clientWidth + 1 && /hidden|clip/.test(t.s.overflowX)) say('clipped', t, '');
  }
  const rgb = c => { const x = document.createElement('canvas').getContext('2d', {willReadFrequently: true}); x.fillStyle = c; x.fillRect(0, 0, 1, 1); const d = x.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const lum = c => c.slice(0, 3).map(v => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0);
  for (const t of all) {
    let b = t.e, bg = [255, 255, 255, 1], image = false;
    while (b) { const s = getComputedStyle(b), c = rgb(s.backgroundColor); if (s.backgroundImage !== 'none') image = true; if (c[3] === 1) { bg = c; break; } b = b.parentElement; }
    const ink = rgb(t.s.color);
    if (image || ink[3] < 1) continue;
    const [hi, lo] = [lum(ink), lum(bg)].sort((x, y) => y - x), ratio = (hi + 0.05) / (lo + 0.05);
    if (ratio > 1.5 && ratio < (t.size >= 24 ? 3 : 4.5)) say('low contrast', t, ratio.toFixed(1));
  }
  // Under 1.5 means the real background is artwork behind the text, which this cannot see.
  const boxes = [...seen].map(e => [e, e.getBoundingClientRect()]);
  for (const h of document.querySelectorAll('h2,h3,h4')) {
    if (!h.checkVisibility()) continue;
    const a = h.getBoundingClientRect(), rest = boxes.filter(([e]) => !h.contains(e) && !e.contains(h));
    const above = Math.min(...rest.filter(([, b]) => b.bottom <= a.top + 2 && b.right > a.left && b.left < a.right).map(([, b]) => a.top - b.bottom));
    const below = Math.min(...rest.filter(([, b]) => b.top >= a.bottom - 2 && b.right > a.left && b.left < a.right).map(([, b]) => b.top - a.bottom));
    if (isFinite(above) && isFinite(below) && above < below * 2) notes.push(['space above heading under 2x below', `${label(h)} ${Math.round(above)}/${Math.round(below)}`]);
  }
  const title = Math.max(0, ...all.filter(t => t.e.closest('h1')).map(t => t.size));
  if (!title) notes.push(['no h1', '']);
  else for (const t of all) if (!t.e.closest('h1') && t.size >= title) say('as large as the h1', t, t.size);
  const wide = document.documentElement.scrollWidth - innerWidth;
  if (wide > 1) notes.push(['page scrolls sideways', wide + 'px']);
  const weights = [...new Set(all.map(t => t.weight))].sort();
  if (weights.length > 3) notes.push(['more than 3 weights', weights.join(' ')]);
  const sizes = [...new Set(all.map(t => Math.round(t.size * 10) / 10))];
  const before = all.map(t => t.size);
  document.documentElement.style.fontSize = '24px';
  await new Promise(r => setTimeout(r, 100));
  const fixed = all.filter((t, i) => parseFloat(getComputedStyle(t.e).fontSize) < before[i] * 1.2);
  const spill = document.documentElement.scrollWidth - innerWidth;
  if (spill > 1 && spill > wide) notes.push(['scrolls sideways at 150% text', spill + 'px']);
  document.documentElement.style.fontSize = '';
  if (fixed.length) notes.push(['ignores the browser text size (use rem)', `${fixed.length} of ${all.length} elements, e.g. ${label(fixed[0].e)}`]);
  return {sizes, notes};
}

// Fallback faces with the web font's own metrics, one per weight, so the swap moves nothing.
function fallbacks() {
  const c = document.createElement('canvas').getContext('2d');
  const sample = document.body.innerText.replace(/\s+/g, ' ').slice(0, 2000);
  const read = font => { c.font = font; const m = c.measureText(sample); return [m.width, m.fontBoundingBoxAscent, m.fontBoundingBoxDescent]; };
  const pct = n => (n * 100).toFixed(1) + '%';
  const faces = [...document.fonts].filter(f => f.status === 'loaded' && f.style === 'normal' && !/fallback/i.test(f.family));
  return faces.flatMap(face => {
    const f = face.family.replace(/["']/g, '');
    const local = /mono/i.test(f) ? 'Courier New' : /serif/i.test(f) && !/sans/i.test(f) ? 'Times New Roman' : 'Arial';
    const [low, high] = face.weight.replace('normal', '400').replace('bold', '700').split(' ').map(Number);
    return (high ? [[400, `${low} 500`], [700, `501 ${high}`]] : [[low, low]]).map(([w, range]) => {
      const [width, up, down] = read(`${w} 1000px "${f}"`), k = width / read(`${w > 500 ? 700 : 400} 1000px "${local}"`)[0];
      return `@font-face{font-family:"${f} Fallback";font-weight:${range};src:local("${local}${w > 500 ? ' Bold' : ''}");size-adjust:${pct(k)};ascent-override:${pct(up / 1000 / k)};descent-override:${pct(down / 1000 / k)};line-gap-override:0%}`;
    });
  });
}

fs.mkdirSync(out, {recursive: true});
const browser = await launch();
if (!pages.length) {
  const tab = await browser.newPage();
  await tab.goto(base, {waitUntil: 'networkidle'}).catch(() => {});
  const found = await tab.evaluate(() => [...new Set([
    '/', ...[...document.links].filter(a => a.origin === location.origin && !/\.(?!html)\w+$/.test(a.pathname)).map(a => a.pathname.replace(/(^|\/)index\.html$/, '$1')),
  ])]);
  if (found.length === 1) found.push(...await tab.evaluate(() => [...document.querySelectorAll('nav button, [role=tab]')].filter(b => b.ariaSelected !== 'true').map(b => '/>' + b.textContent.trim())));
  pages = found.slice(0, 8);
  console.log(`Pages: ${pages.join(' ')}${found.length > 8 ? `  (not measured: ${found.slice(8).join(' ')})` : ''}`);
  await tab.close();
}
const results = (await Promise.all([390, 1440].flatMap(width => pages.map(async page => {
  const tab = await browser.newPage({viewport: {width, height: 900}, reducedMotion: 'reduce'});
  await tab.route(/\.(woff2?|ttf|otf)(\?|$)/, async route => { await new Promise(r => setTimeout(r, 400)); await route.continue().catch(() => {}); });
  await tab.addInitScript(() => {
    window.__shift = [];
    new PerformanceObserver(list => {
      for (const e of list.getEntries()) if (!e.hadRecentInput)
        window.__shift.push([e.value, e.sources.map(s => s.node?.id ? '#' + s.node.id : s.node?.className || s.node?.nodeName || '?').slice(0, 3).join(', ')]);
    }).observe({type: 'layout-shift', buffered: true});
  });
  const [url, click] = page.split('>');
  const reply = await tab.goto(new URL(url, base).href);
  if (!reply.ok()) { console.log(`Not measured: ${page} answers ${reply.status()}`); return null; }
  await tab.waitForTimeout(1200);
  if (click) { await tab.getByText(click, {exact: false}).or(tab.getByRole('button', {name: click})).first().click(); await tab.waitForTimeout(300); }
  const shift = await tab.evaluate(() => window.__shift);
  // Trigger scroll reveals, so no section is photographed blank.
  await tab.addStyleTag({content: '*{content-visibility:visible!important}'});
  const height = await tab.evaluate(async () => {
    for (let y = 0; y < document.body.scrollHeight; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 40)); }
    scrollTo(0, 0);
    return document.documentElement.scrollHeight;
  });
  await tab.waitForTimeout(200);
  const shot = (await tab.screenshot({fullPage: true, animations: 'disabled'})).toString('base64');
  const faces = await tab.evaluate(fallbacks);
  const result = {width, page, height, shot, faces, shift, ...await tab.evaluate(measure)};
  if (width === 390) {
    await tab.setViewportSize({width: 320, height: 900});
    const spill = await tab.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    if (spill > 1) result.notes.push(['scrolls sideways at 320px', spill + 'px']);
  }
  return result;
})))).filter(Boolean);

const sheets = [];
let crowded = false;
for (const [width, scale] of [[390, 1], [1440, 0.55]]) {
  const mine = results.filter(r => r.width === width);
  // Long pages become side-by-side strips, so every sheet stays readable at full size.
  const strip = width === 390 ? 960 : 1700, w = width * scale;
  const tiles = mine.flatMap(r => Array.from({length: Math.ceil(r.height / strip)}, (_, i) =>
    `<div style="width:${w}px;height:${Math.min(strip, r.height - i * strip) * scale}px;background:url(data:image/png;base64,${r.shot}) 0 ${-i * strip * scale}px/${w}px auto"></div>`));
  const perSheet = width === 390 ? 8 : 4;
  for (let i = 0; i < tiles.length; i += perSheet) {
    const tab = await browser.newPage({viewport: {width: Math.min(tiles.length - i, perSheet / 2) * (w + 16) | 0, height: 200}});
    await tab.setContent(`<body style="margin:0;display:flex;flex-wrap:wrap;gap:16px;align-items:start;background:#888">${tiles.slice(i, i + perSheet).join('')}`);
    const file = `${out}/${width}-${i / perSheet + 1}.png`;
    await tab.screenshot({path: file, fullPage: true});
    sheets.push(file);
  }
  const sizes = [...new Set(mine.flatMap(r => r.sizes))].sort((a, b) => a - b);
  const near = sizes.filter((s, i) => s >= 20 && i && s / sizes[i - 1] < 1.2);
  if (near.length) crowded = true;
  console.log(`${width}px: ${sizes.length} sizes: ${sizes.join(' ')}${near.length ? `  (under 1.2x the step below: ${near.join(' ')})` : ''}`);
}
const rules = new Map();
for (const r of results) {
  const total = r.shift.reduce((sum, [v]) => sum + v, 0);
  if (total > 0.01) r.notes.push(['layout shift', `${total.toFixed(3)} from ${r.shift.sort((a, b) => b[0] - a[0])[0][1]}`]);
  for (const [rule, what] of r.notes) rules.set(rule, (rules.get(rule) || new Set()).add(`${r.width}${r.page} ${what}`));
}
for (const [rule, where] of rules) console.log(`- ${rule} (${where.size}): ${[...where].slice(0, 4).join('; ')}`);
if (!rules.size && !crowded) console.log('No problems found.');
console.log('Fallback faces:\n' + [...new Set(results.flatMap(r => r.faces))].join('\n'));
console.log(`Look at: ${sheets.join(' ')}`);
await browser.close();
process.exit(0);
