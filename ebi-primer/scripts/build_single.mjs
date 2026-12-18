// dist-single/index.html をリポジトリ直下の ebi-primer_standalone.html にコピーし、外部参照が無いか検査する。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const src = path.join(root, 'dist-single/index.html');
const dst = path.join(root, '../ebi-primer_standalone.html');
const html = fs.readFileSync(src, 'utf8');
const markup = html.replace(/<script[\s\S]*?<\/script>/g, "").replace(/<style[\s\S]*?<\/style>/g, "");
const ext = [...markup.matchAll(/(?:src|href)="(?!data:|#)([^"]+)"/g)].map((m) => m[1]);
if (ext.length) { console.log('FAIL: 外部参照あり: ' + ext.join(', ')); process.exit(1); }
if (/https?:\/\/(?!www\.w3\.org)[^\s"'<>)]+/.test(html.replace(/<script[\s\S]*?<\/script>/g, ''))) { console.log('WARN: HTML内にURLあり'); }
fs.copyFileSync(src, dst);
console.log(`OK: ${path.relative(process.cwd(), dst)} (${(fs.statSync(dst).size / 1024).toFixed(0)} KB)`);
