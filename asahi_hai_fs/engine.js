/*ENGINE_START*/
/* 計算エンジン（DOM非依存）：Excel シート02・03 の数理モデル再現 ＋ モンテカルロ ＋ ロバスト性テスト */
var Engine = (function () {
  'use strict';

  function defaultSettings(data) {
    var p = data.params;
    return {
      payoutRate: p.payoutRate, weightMain: p.weightMain, weightCompare: p.weightCompare,
      convMode: p.convMode, epsilon: p.epsilon, tau: p.tau,
      useNegative: p.useNegative, excludeDuplicate: p.excludeDuplicate,
      buyThreshold: p.buyThreshold, holdThreshold: p.holdThreshold, zThreshold: p.zThreshold,
      tierPts: Object.assign({}, data.tierPoints),
      catW: Object.assign({}, data.categoryWeights),
      stanceW: Object.assign({}, data.stanceWeights),
      rainBoost: 0
    };
  }

  /* 4.1 明細1件の加重点 v_k */
  function recordValue(rec, s) {
    var b = s.tierPts[rec.tier];
    if (b === undefined) b = 0;
    var r = b < 0 ? b * s.useNegative : b;
    var d = (s.excludeDuplicate == 1 && rec.isDuplicate == 1) ? 0 : 1;
    var cw = s.catW[rec.category]; if (cw === undefined) cw = 1;
    var sw = s.stanceW[rec.stance]; if (sw === undefined) sw = 1;
    var v = r * cw * sw;
    if (s.rainBoost) {
      if (rec.rainMention === 'プラス') v += s.rainBoost;
      else if (rec.rainMention === 'マイナス') v -= s.rainBoost;
    }
    return v * d;
  }

  /* 馬番 i の加重スコア S_i（全518行をそのまま合算） */
  function scores(data, s) {
    var H = data.horses.length, S = new Array(H), i;
    for (i = 0; i < H; i++) S[i] = 0;
    var ev = data.evaluations;
    for (i = 0; i < ev.length; i++) S[ev[i].horseNo - 1] += recordValue(ev[i], s);
    return S;
  }

  /* S → 独自勝率 m（モード1：比例配分 / モード2：Softmax） */
  function toWinProb(S, s, out) {
    var H = S.length, i, sum = 0;
    var m = out || new Array(H);
    if (s.convMode == 2) {
      var mx = -Infinity;
      for (i = 0; i < H; i++) if (S[i] > mx) mx = S[i];
      for (i = 0; i < H; i++) { m[i] = Math.exp((S[i] - mx) / s.tau); sum += m[i]; }
    } else {
      for (i = 0; i < H; i++) { m[i] = Math.max(S[i], 0) + s.epsilon; sum += m[i]; }
    }
    for (i = 0; i < H; i++) m[i] /= sum;
    return m;
  }

  /* 市場支持率 q（正規化）と Σq_raw */
  function marketProb(odds, R, out) {
    var H = odds.length, i, sum = 0, q = out || new Array(H);
    for (i = 0; i < H; i++) { q[i] = R / odds[i]; sum += q[i]; }
    for (i = 0; i < H; i++) q[i] /= sum;
    return { q: q, sumRaw: sum };
  }

  function judge(ev, div, s) {
    var th = 1 / s.payoutRate;
    if (ev >= s.buyThreshold && div > th) return 'buy';
    if (ev > s.holdThreshold && div > th) return 'hold';
    return 'skip';
  }
  var JUDGE_LABEL = { buy: '購入候補', hold: '原則見送り', skip: '見送り' };

  /* Excel RANK(降順/昇順) と同じ同順位処理 */
  function rank(arr, desc) {
    return arr.map(function (v) {
      var c = 1;
      for (var j = 0; j < arr.length; j++) if (desc ? arr[j] > v : arr[j] < v) c++;
      return c;
    });
  }

  /* 4.1〜4.3 全計算 */
  function compute(data, s, odds) {
    var H = data.horses.length, R = s.payoutRate, w = s.weightMain, w2 = s.weightCompare;
    var S = scores(data, s);
    var m = toWinProb(S, s);
    var mk = marketProb(odds, R);
    var q = mk.q;
    var rows = [], i, Ls = [], dkl = 0, djs = 0, buy = 0, hold = 0, buyCmp = 0;
    for (i = 0; i < H; i++) {
      var h = data.horses[i], O = odds[i];
      var div = m[i] / q[i];
      var p = w * m[i] + (1 - w) * q[i];
      var p2 = w2 * m[i] + (1 - w2) * q[i];
      var evInt = 100 * p * O, evCmp = 100 * p2 * O;
      var L = Math.log((m[i] / (1 - m[i])) / (q[i] / (1 - q[i])));
      var k = m[i] * Math.log(m[i] / q[i]);
      var M = (m[i] + q[i]) / 2;
      var jsd = 0.5 * (m[i] * Math.log(m[i] / M) + q[i] * Math.log(q[i] / M));
      var j1 = judge(evInt, div, s), j2 = judge(evCmp, div, s);
      if (j1 === 'buy') buy++; else if (j1 === 'hold') hold++;
      if (j2 === 'buy') buyCmp++;
      dkl += k; djs += jsd; Ls.push(L);
      var pNeed = (s.buyThreshold / 100) / O;
      rows.push({
        no: h.horseNo, frame: h.frameNo, name: h.horseName, odds: O, initialOdds: h.initialOdds,
        S: S[i], m: m[i], ownOdds: R / m[i], qRaw: R / O, q: q[i], div: div,
        p: p, intOdds: R / p, p2: p2,
        evOwn: 100 * m[i] * O, evReal: 100 * q[i] * O, evInt: evInt, evCmp: evCmp,
        judge: j1, judgeCmp: j2,
        dp: m[i] - q[i], L: L, kl: k, M: M, js: jsd,
        wmin: div > 1 / R ? (1 / R - 1) / (div - 1) : null,
        breakEvenProb: 1 / O, buyLineProb: pNeed,
        needM: w > 0 ? (pNeed - (1 - w) * q[i]) / w : null,
        /* 現在の p のまま統合EVが購入ライン / 100円 になる現実オッズ */
        beOddsBuy: (s.buyThreshold / 100) / p, beOdds100: 1 / p
      });
    }
    var mean = Ls.reduce(function (a, b) { return a + b; }, 0) / H;
    var sd = Math.sqrt(Ls.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0) / H); // STDEV.P
    var ownRank = rank(m, true), realRank = rank(odds, false);
    rows.forEach(function (r, idx) {
      r.Z = sd > 0 ? (r.L - mean) / sd : 0;
      r.highZ = Math.abs(r.Z) >= s.zThreshold ? (r.Z > 0 ? 'pos' : 'neg') : null;
      r.ownRank = ownRank[idx]; r.realRank = realRank[idx];
    });
    return {
      rows: rows, m: m, q: q, S: S,
      sumQraw: mk.sumRaw, dkl: dkl, djs: djs, Lmean: mean, Lsd: sd,
      buyCount: buy, holdCount: hold, buyCountCmp: buyCmp
    };
  }

  /* ---------- 乱数ユーティリティ ---------- */
  function gauss(rng) {
    var u = 0, v = 0;
    while (u === 0) u = rng();
    v = rng();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  }

  /* Plackett-Luce：上位 k 頭の着順を生成（out に馬インデックスを格納） */
  function drawOrder(w, total, k, rng, used, out) {
    var H = w.length, rem = total, place, i;
    for (i = 0; i < H; i++) used[i] = 0;
    for (place = 0; place < k; place++) {
      var r = rng() * rem, acc = 0, pick = -1;
      for (i = 0; i < H; i++) {
        if (used[i]) continue;
        pick = i; acc += w[i];
        if (r < acc) break;
      }
      used[pick] = 1; out[place] = pick; rem -= w[pick];
      if (rem <= 0) rem = 1e-300;
    }
    return out;
  }

  function drawWinner(cum, total, rng) {
    var r = rng() * total, H = cum.length;
    for (var i = 0; i < H; i++) if (r < cum[i]) return i;
    return H - 1;
  }

  /* 5.1 モンテカルロ・レースシミュレーション
     probs: 使用確率ベクトル / odds: 現実オッズ / targets: 購入対象の馬インデックス配列 */
  function runMonteCarlo(probs, odds, n, targets, opts) {
    opts = opts || {};
    var rng = opts.rng || Math.random;
    var H = probs.length, i, t;
    var total = 0, cum = new Float64Array(H);
    for (i = 0; i < H; i++) { total += probs[i]; cum[i] = total; }
    var wins = new Int32Array(H), top3 = new Int32Array(H);
    var used = new Uint8Array(H), order = new Int32Array(5);
    var k = n === 1 ? 5 : 3;
    var isT = new Uint8Array(H); targets.forEach(function (x) { isT[x] = 1; });
    var stake = targets.length * 100;
    var series = targets.length ? new Float64Array(n) : null;
    var cumP = 0, curL = 0, maxL = 0, hitRaces = 0, lastOrder = null;
    for (t = 0; t < n; t++) {
      drawOrder(probs, total, k, rng, used, order);
      var w0 = order[0];
      wins[w0]++; top3[w0]++; top3[order[1]]++; top3[order[2]]++;
      if (targets.length) {
        var pay = isT[w0] ? 100 * odds[w0] : 0;
        cumP += pay - stake; series[t] = cumP;
        if (pay > 0) { hitRaces++; curL = 0; } else { curL++; if (curL > maxL) maxL = curL; }
      }
      if (n === 1) lastOrder = Array.prototype.slice.call(order, 0, 5);
    }
    var horses = [];
    for (i = 0; i < H; i++) {
      var wr = wins[i] / n;
      horses.push({
        idx: i, wins: wins[i], winRate: wr, top3Rate: top3[i] / n,
        roi: wr * odds[i] * 100, theoryEV: probs[i] / total * odds[i] * 100
      });
    }
    var res = { n: n, horses: horses, order: lastOrder };
    if (targets.length) {
      /* 収支セット試行：setLen レース × sets セットの黒字確率 */
      var setLen = Math.max(n, 100), sets = opts.sets || 200, plus = 0, setProfits = new Float64Array(sets);
      for (var sIdx = 0; sIdx < sets; sIdx++) {
        var pr = 0;
        for (t = 0; t < setLen; t++) {
          var wn = drawWinner(cum, total, rng);
          pr += (isT[wn] ? 100 * odds[wn] : 0) - stake;
        }
        setProfits[sIdx] = pr;
        if (pr > 0) plus++;
      }
      res.bank = {
        targets: targets.slice(), stakePerRace: stake, profit: cumP, invest: stake * n,
        roi: (cumP + stake * n) / (stake * n) * 100, hitRaces: hitRaces, maxLosing: maxL,
        series: series, setLen: setLen, sets: sets, plusRate: plus / sets,
        setMedian: percentile(Array.prototype.slice.call(setProfits).sort(function (a, b) { return a - b; }), 0.5)
      };
    }
    return res;
  }

  /* PERCENTILE.INC 相当（sorted は昇順） */
  function percentile(sorted, p) {
    var n = sorted.length;
    if (!n) return NaN;
    var x = (n - 1) * p, lo = Math.floor(x), hi = Math.ceil(x);
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (x - lo);
  }

  /* 5.2 オッズ変動＆ロバスト性ストレステスト
     opts: { delta, noise:'uniform'|'lognormal', wJitter, bootstrap, n, rng } */
  function runStress(data, s, odds, opts) {
    var rng = opts.rng || Math.random;
    var H = data.horses.length, n = opts.n, delta = opts.delta, R = s.payoutRate, i, t;
    var S0 = scores(data, s), m = toWinProb(S0, s), mBase = m.slice();
    var evVec = null, evIds = null, E = 0, Sb = new Array(H);
    if (opts.bootstrap) {
      var map = {};
      evIds = [];
      data.evaluations.forEach(function (rec) {
        if (!map[rec.evaluatorId]) { map[rec.evaluatorId] = new Float64Array(H); evIds.push(rec.evaluatorId); }
        map[rec.evaluatorId][rec.horseNo - 1] += recordValue(rec, s);
      });
      E = evIds.length;
      evVec = evIds.map(function (id) { return map[id]; });
    }
    var evs = new Float64Array(H * n), buyC = new Int32Array(H), ev100C = new Int32Array(H);
    var oT = new Array(H), q = new Array(H), th = 1 / R;
    for (t = 0; t < n; t++) {
      if (evVec) {
        for (i = 0; i < H; i++) Sb[i] = 0;
        for (var e = 0; e < E; e++) {
          var vec = evVec[(rng() * E) | 0];
          for (i = 0; i < H; i++) Sb[i] += vec[i];
        }
        toWinProb(Sb, s, m);
      }
      for (i = 0; i < H; i++) {
        var mult = opts.noise === 'lognormal' ? Math.exp(delta * gauss(rng)) : 1 - delta + 2 * delta * rng();
        oT[i] = Math.max(1.1, odds[i] * mult);
      }
      marketProb(oT, R, q);
      var w = s.weightMain;
      if (opts.wJitter) w = Math.min(0.95, Math.max(0.05, w - 0.1 + 0.2 * rng()));
      for (i = 0; i < H; i++) {
        var p = w * m[i] + (1 - w) * q[i];
        var ev = 100 * p * oT[i], div = m[i] / q[i];
        evs[i * n + t] = ev;
        if (div > th) {
          if (ev >= s.buyThreshold) buyC[i]++;
          if (ev > 100) ev100C[i]++;
        }
      }
    }
    var out = [];
    for (i = 0; i < H; i++) {
      var arr = Array.prototype.slice.call(evs.subarray(i * n, (i + 1) * n)).sort(function (a, b) { return a - b; });
      out.push({
        idx: i, buyRate: buyC[i] / n, ev100Rate: ev100C[i] / n,
        p5: percentile(arr, 0.05), p50: percentile(arr, 0.5), p95: percentile(arr, 0.95)
      });
    }
    return { n: n, horses: out, baseM: mBase };
  }

  return {
    defaultSettings: defaultSettings, recordValue: recordValue, scores: scores,
    toWinProb: toWinProb, marketProb: marketProb, judge: judge, JUDGE_LABEL: JUDGE_LABEL,
    compute: compute, runMonteCarlo: runMonteCarlo, runStress: runStress, percentile: percentile
  };
})();
if (typeof module !== 'undefined' && module.exports) module.exports = Engine;
/*ENGINE_END*/
