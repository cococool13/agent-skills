#!/usr/bin/env node
// Fail on any font size outside the type scale. node type-gate.mjs SCALE_FILE SOURCE...
import fs from 'node:fs';
import path from 'node:path';
const [scale, ...roots] = process.argv.slice(2);
const files = roots.flatMap(function walk(p) {
  if (/(^|\/)(node_modules|dist|build|\.\w[^/]*)$/.test(p)) return [];
  return fs.statSync(p).isDirectory() ? fs.readdirSync(p).flatMap(f => walk(path.join(p, f))) : [p];
});
const raw = [
  [/\.(css|scss|html|vue|svelte|astro)$/, /font-size:\s*(?!\s|var\(|inherit|100%)[^;}]+|(?<![-\w])font:\s*(?!\s|inherit|var\()[^;}]*\d[^;}]*/g],
  [/\.([jt]sx?|html|vue|svelte|astro)$/, /(?<![-\w])text-\[(?:length:)?(?:[\d.]|clamp|calc|min|max)[^\]]*\]|(?<![-\w])text-(?:xs|sm|base|lg|\d?xl)(?![-\w])|fontSize:\s*['"]?(?:[\d.]|clamp|calc|min|max)[^,}]*/g],
  [/\.swift$/, /\.system\(\s*size:[^)]*\)?|\.custom\([^)]*size:[^)]*\)?|\.font\(\.(?!system|custom)\w+[^)]*\)/g],
  [/\.kt$/, /fontSize\s*=\s*[\d.]+\.sp/g],
];
let bad = 0;
for (const file of files) {
  const text = fs.readFileSync(file, 'utf8'), isScale = path.resolve(file) === path.resolve(scale);
  for (const [kind, pattern] of raw) if (kind.test(file)) for (const hit of text.matchAll(pattern)) {
    const line = text.slice(0, hit.index).split('\n').length;
    if (isScale && !/\.css$/.test(file)) continue;
    console.error(`${file}:${line} ${hit[0].trim()} is not on the type scale (${scale})`);
    bad++;
  }
}
if (bad) process.exit(1);
