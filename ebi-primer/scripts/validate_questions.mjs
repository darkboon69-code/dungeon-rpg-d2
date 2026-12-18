// 問題データ検証。出力はサマリー＋違反IDのみ。
// 使い方: npm run validate:questions            （全50問・40+10の厳密検証）
//         npm run validate:questions -- --partial （作成途中：件数チェックを緩和）
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), '../src/data/questions');
const partial = process.argv.includes('--partial');
const FILES = [['quiz_01.json', 'quiz', 'Q'], ['quiz_02.json', 'quiz', 'Q'], ['quiz_03.json', 'quiz', 'Q'], ['quiz_04.json', 'quiz', 'Q'], ['listen_01.json', 'listening', 'L']];
const errors = [];
const err = (id, msg) => errors.push(`${id}: ${msg}`);
const all = [];

for (const [file, mode] of FILES) {
  const p = path.join(dir, file);
  if (!fs.existsSync(p)) { if (!partial) err(file, 'ファイルなし'); continue; }
  let arr;
  try { arr = JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { err(file, 'JSON不正'); continue; }
  if (!partial && arr.length !== 10) err(file, `10問ではない(${arr.length})`);
  for (const q of arr) { if (q.mode !== mode) err(q.id, `mode が ${mode} ではない`); all.push(q); }
}

const isJa = (s) => /[\u3040-\u30ff\u4e00-\u9fff]/.test(s);
const words = (s) => s.trim().split(/\s+/).length;
const need = ['id', 'mode', 'unit', 'difficulty', 'promptJa', 'audioTextEn', 'audioUrlEn', 'transcriptEn', 'transcriptJa', 'choices', 'explanationJa'];

const seen = new Set();
let longest = 0, shortest = 0, judged = 0;
for (const q of all) {
  if (seen.has(q.id)) err(q.id, 'ID重複'); seen.add(q.id);
  for (const k of need) if (q[k] === undefined || q[k] === '') err(q.id, `必須欠落 ${k}`);
  if (typeof q.audioTextEn !== 'string' || !q.audioTextEn.trim()) err(q.id, 'audioTextEn が空');
  if (q.mode === 'quiz' && !q.questionText) err(q.id, 'quiz に questionText なし');
  if (q.mode === 'listening' && q.questionText !== null) err(q.id, 'listening の questionText は null');
  if (q.audioUrlEn !== `/audio/en/${q.id}.mp3`) err(q.id, 'audioUrlEn 規則違反');
  const ch = q.choices;
  if (!Array.isArray(ch) || ch.length !== 4) { err(q.id, '選択肢が4件でない'); continue; }
  if (ch.filter((c) => c.isCorrect).length !== 1) { err(q.id, '正解が1件でない'); continue; }
  const texts = ch.map((c) => c.text);
  if (new Set(texts).size !== 4) err(q.id, '選択肢重複');
  const lens = texts.map((t) => t.length);
  const min = Math.min(...lens), max = Math.max(...lens);
  if (texts.every(isJa)) {
    if (max / min > 1.3) err(q.id, `日本語文字数比 ${(max / min).toFixed(2)} > 1.30`);
  } else {
    if (min >= 10 ? max / min > 1.35 : max - min > 4) err(q.id, `英語文字数差 min=${min} max=${max}`);
    const w = texts.map(words);
    if (Math.max(...w) - Math.min(...w) > 2) err(q.id, '語数差 > 2');
  }
  const endsDot = texts.map((t) => /[.!?]$/.test(t));
  if (new Set(endsDot).size > 1) err(q.id, '末尾ピリオドが不統一');
  const caps = texts.map((t) => /^[A-Z]/.test(t));
  if (new Set(caps).size > 1) err(q.id, '大文字開始が不統一');
  if (texts.some((t) => /[（(].*[）)]/.test(t)) && texts.filter((t) => /[（(]/.test(t)).length !== 4) err(q.id, '括弧補足が一部のみ');
  const ci = ch.findIndex((c) => c.isCorrect);
  if (lens.filter((l) => l === max).length === 1 && lens[ci] === max) longest++;
  if (lens.filter((l) => l === min).length === 1 && lens[ci] === min) shortest++;
  judged++;
}

const quiz = all.filter((q) => q.mode === 'quiz').length, listen = all.filter((q) => q.mode === 'listening').length;
if (!partial) {
  if (all.length !== 50 || quiz !== 40 || listen !== 10) err('TOTAL', `件数不正 total=${all.length} quiz=${quiz} listening=${listen}`);
}
const pct = (n) => (judged ? Math.round((n / judged) * 100) : 0);
if (!partial || judged >= 20) {
  if (pct(longest) > 30) err('TOTAL', `正解が単独最長 ${pct(longest)}% > 30%`);
  if (pct(shortest) > 30) err('TOTAL', `正解が単独最短 ${pct(shortest)}% > 30%`);
}

if (errors.length) {
  console.log(`FAIL: ${errors.length} errors`);
  for (const e of errors) console.log(e);
  process.exit(1);
}
console.log(`PASS: ${all.length}/${partial ? all.length : 50} questions valid (quiz: ${quiz}, listening: ${listen}, longestCorrect: ${pct(longest)}%, shortestCorrect: ${pct(shortest)}%)`);
