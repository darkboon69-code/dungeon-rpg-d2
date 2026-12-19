#!/usr/bin/env node
/* 自動検算：ビルド済み asahi_hai_fs_sim.html に埋め込まれた計算エンジンとデータを取り出し、
   (1) 仕様書 7.1 のベンチマーク値、(2) Excel シート02・03 の全18頭×全列 と照合する。 */
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const dir = __dirname;
const html = fs.readFileSync(path.join(dir, 'asahi_hai_fs_sim.html'), 'utf8');
const engSrc = html.slice(html.indexOf('/*ENGINE_START*/'), html.indexOf('/*ENGINE_END*/'));
const ctx = {}; vm.createContext(ctx); vm.runInContext(engSrc + '\nthis.Engine = Engine;', ctx);
const Engine = ctx.Engine;
const dataTxt = html.match(/<script id="race-data" type="application\/json">([\s\S]*?)<\/script>/)[1];
const DATA = JSON.parse(dataTxt);
const REF = JSON.parse(fs.readFileSync(path.join(dir, 'excel_reference.json'), 'utf8'));

let pass = 0, fail = 0;
const fails = [];
function chk(label, got, exp, tol) {
  let ok;
  if (typeof exp === 'string' || exp === null) ok = got === exp;
  else ok = Math.abs(got - exp) <= tol;
  if (ok) pass++; else { fail++; fails.push(`${label}: got=${got} exp=${exp}`); }
}

// ---- 0. 外部依存チェック ----
const ext = html.match(/<(script|link|img|iframe)[^>]+(src|href)=["']?(https?:)?\/\//gi) || [];
const fetchUse = /\bfetch\(|XMLHttpRequest|@import|url\(\s*['"]?https?:/.test(html);
chk('外部リソース参照数', ext.length + (fetchUse ? 1 : 0), 0, 0);
chk('明細件数', DATA.evaluations.length, 518, 0);
chk('予想家数', new Set(DATA.evaluations.map(e => e.evaluatorId)).size, 86, 0);

const s = Engine.defaultSettings(DATA);
const odds = DATA.horses.map(h => h.initialOdds);
const res = Engine.compute(DATA, s, odds);
const byNo = no => res.rows[no - 1];
const T4 = 1e-4, TEV = 0.01;

// ---- 1. 仕様書 7.1 ベンチマーク ----
const BENCH = [
  [14, 'ボーデコール', 208, 0.143595, 0.051992, 2.7618, 0.079473, 121.59, '購入候補', 1.4222, 0.1419],
  [9, 'カレンハウ', 62, 0.043044, 0.025334, 1.6991, 0.030647, 96.23, '見送り', 1.0202, 0.3576],
  [5, 'ブレイクソロ', 49, 0.034091, 0.023057, 1.4785, 0.026368, 90.97, '見送り', 0.9170, 0.5224],
  [13, 'シェフザーデ', 243, 0.167700, 0.118729, 1.4125, 0.133420, 89.39, '見送り', 0.9171, 0.6061],
  [4, 'サトノハクマイ', 268, 0.184917, 0.150091, 1.2320, 0.160539, 85.09, '見送り', 0.8097, '対象外'],
  [11, 'ブラッドバローズ', 153, 0.105716, 0.189401, 0.5582, 0.164295, 69.00, '見送り', 0.1515, '対象外'],
];
const benchLines = [];
for (const [no, name, S, m, q, div, p, ev, j, Z, wmin] of BENCH) {
  const r = byNo(no);
  const before = fail;
  chk(`#${no} 馬名`, r.name, name);
  chk(`#${no} S`, r.S, S, T4);
  chk(`#${no} m`, r.m, m, T4);
  chk(`#${no} q`, r.q, q, T4);
  chk(`#${no} m/q`, r.div, div, T4);
  chk(`#${no} p`, r.p, p, T4);
  chk(`#${no} 統合EV`, r.evInt, ev, TEV);
  chk(`#${no} 判定`, Engine.JUDGE_LABEL[r.judge], j);
  chk(`#${no} Z`, r.Z, Z, T4);
  if (typeof wmin === 'string') chk(`#${no} w_min`, r.wmin === null ? '対象外' : r.wmin, wmin);
  else chk(`#${no} w_min`, r.wmin, wmin, T4);
  benchLines.push(`  #${String(no).padStart(2)} ${name.padEnd(8, '　')} S=${r.S} m=${r.m.toFixed(6)} q=${r.q.toFixed(6)} m/q=${r.div.toFixed(4)} p=${r.p.toFixed(6)} EV=${r.evInt.toFixed(2)} ${Engine.JUDGE_LABEL[r.judge]} Z=${r.Z.toFixed(4)} wmin=${r.wmin === null ? '対象外' : r.wmin.toFixed(4)}  ${fail === before ? 'OK' : 'NG'}`);
}
chk('Σq_raw', res.sumQraw, 1.005678, 1e-6);
chk('D_KL', res.dkl, 0.168157, 1e-6);
chk('D_JS', res.djs, 0.043423, 1e-6);
chk('購入候補頭数', res.buyCount, 1, 0);
const benchPass = pass, benchFail = fail;

// ---- 2. Excel シート02・03 全18頭×全列照合 ----
const D_MAP = {
  '加重スコア S': 'S', '独自勝率 m': 'm', '独自オッズ': 'ownOdds', '独自人気': 'ownRank', '現実オッズ': 'odds', '現実人気': 'realRank',
  '生支持率 q_raw': 'qRaw', '市場支持率 q': 'q', '乖離率 m/q': 'div', '統合勝率 p': 'p', '統合オッズ': 'intOdds',
  '独自EV': 'evOwn', '現実EV': 'evReal', '統合EV（w）': 'evInt', '統合EV（比較w）': 'evCmp',
};
const A_MAP = {
  '②確率差 Δp': 'dp', '③対数オッズ比 L': 'L', '④KL寄与 k': 'kl', 'M=(m+q)/2': 'M', '⑤JS寄与': 'js', '⑥Zスコア': 'Z',
  '損益分岐勝率 1/O': 'breakEvenProb', 'EV110円必要勝率': 'buyLineProb', '110円に必要な m（現w）': 'needM',
};
const p2 = pass, f2 = fail;
REF.dashboard.forEach((ref, i) => {
  const r = res.rows[i];
  for (const [col, key] of Object.entries(D_MAP)) {
    const tol = /EV/.test(col) ? 1e-6 : 1e-9 * Math.max(1, Math.abs(ref[col]));
    chk(`02 #${i + 1} ${col}`, r[key], ref[col], tol);
  }
  chk(`02 #${i + 1} 判定（w）`, Engine.JUDGE_LABEL[r.judge], ref['判定（w）']);
  chk(`02 #${i + 1} 判定（比較w）`, Engine.JUDGE_LABEL[r.judgeCmp], ref['判定（比較w）']);
  // 評価件数系（ボトムシートで表示する集計）
  const recs = DATA.evaluations.filter(e => e.horseNo === i + 1);
  const plus = recs.filter(e => DATA.tierPoints[e.tier] > 0).length, minus = recs.filter(e => DATA.tierPoints[e.tier] < 0).length;
  chk(`02 #${i + 1} 本命数`, recs.filter(e => e.tier === 'Tier1').length, ref['本命数'], 0);
  chk(`02 #${i + 1} プラス評価数`, plus, ref['プラス評価数'], 0);
  chk(`02 #${i + 1} マイナス評価数`, minus, ref['マイナス評価数'], 0);
  chk(`02 #${i + 1} 雨プラス言及`, recs.filter(e => e.rainMention === 'プラス').length, ref['雨プラス言及'], 0);
  chk(`02 #${i + 1} 雨マイナス言及`, recs.filter(e => e.rainMention === 'マイナス').length, ref['雨マイナス言及'], 0);
});
REF.analysis.forEach((ref, i) => {
  const r = res.rows[i];
  for (const [col, key] of Object.entries(A_MAP)) chk(`03 #${i + 1} ${col}`, r[key], ref[col], 1e-9);
  const wm = ref['⑦必要信頼度 w_min'];
  if (typeof wm === 'string') chk(`03 #${i + 1} w_min`, r.wmin === null ? wm : r.wmin, wm);
  else chk(`03 #${i + 1} w_min`, r.wmin, wm, 1e-9);
  const flag = ref['高歪みフラグ'] || null;
  chk(`03 #${i + 1} 高歪みフラグ有無`, !!r.highZ === !!flag ? 'ok' : 'ng', 'ok');
});
// Softmax（モード2）：Excel の exp(S/τ) 列から再正規化した値と比較
const sm = Engine.compute(DATA, Object.assign({}, s, { convMode: 2 }), odds);
const eSum = REF.dashboard.reduce((a, r) => a + r['exp(S/τ)'], 0);
REF.dashboard.forEach((ref, i) => chk(`Softmax #${i + 1} m`, sm.rows[i].m, ref['exp(S/τ)'] / eSum, 1e-12));
const fullPass = pass - p2, fullFail = fail - f2;

// ---- 3. 性能（Node 上の参考値） ----
const t0 = Date.now();
const mc = Engine.runMonteCarlo(res.rows.map(r => r.p), odds, 10000, [13]);
const t1 = Date.now();
const st = Engine.runStress(DATA, s, odds, { delta: 0.15, noise: 'uniform', wJitter: true, bootstrap: true, n: 2000 });
const t2 = Date.now();
const mcWin14 = mc.horses[13].winRate;
chk('MC 1万回 #14 勝率 ≈ p', mcWin14, res.rows[13].p, 0.01);

console.log('=== 仕様書7.1 ベンチマーク ===');
benchLines.forEach(l => console.log(l));
console.log(`  KPI Σq_raw=${res.sumQraw.toFixed(6)} D_KL=${res.dkl.toFixed(6)} D_JS=${res.djs.toFixed(6)} 購入候補=${res.buyCount}頭`);
console.log(`  → ${benchPass} 項目 OK / ${benchFail} NG`);
console.log(`=== Excel 02・03 全18頭照合 + Softmax === ${fullPass} 項目 OK / ${fullFail} NG`);
console.log(`=== 性能 === MC 10,000回 ${t1 - t0}ms / ストレス 2,000回(w揺らぎ+ブートストラップ) ${t2 - t1}ms / MC #14 勝率 ${mcWin14.toFixed(4)} (p=${res.rows[13].p.toFixed(4)})`);
console.log(`=== 合計 === ${pass} OK / ${fail} NG`);
if (fail) { console.log(fails.slice(0, 20).join('\n')); process.exit(1); }
