// 台詞＆リスニング音声のバッチ生成（差分のみ）。出力は1行サマリー＋失敗行のみ。
// 使い方: OPENAI_API_KEY=... npm run generate:voices [-- --dry-run] [-- --force]
//   環境変数: TTS_VOICE(既定 coral) / TTS_MODEL(既定 gpt-4o-mini-tts)
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const dry = process.argv.includes('--dry-run');
const force = process.argv.includes('--force');
const MODEL = process.env.TTS_MODEL || 'gpt-4o-mini-tts';
const VOICE = process.env.TTS_VOICE || 'coral';
const INSTR = 'Speak in a clear, cute, gentle, and warm young female private tutor voice. Keep pronunciation crisp and easy to understand.';
const cacheFile = path.join(root, '.voice-cache.json');
const cache = fs.existsSync(cacheFile) ? JSON.parse(fs.readFileSync(cacheFile, 'utf8')) : {};
const sha = (s) => crypto.createHash('sha256').update(s).digest('hex');

// ---- 生成対象の収集 ----
const jobs = new Map(); // outPath(相対) -> { text, lang }
const add = (rel, text, lang) => { if (text && text.trim()) jobs.set(rel, { text, lang }); };
const addJa = (t) => add(`public/audio/ja/${sha(t).slice(0, 12)}.mp3`, t, 'ja'); // ブラウザ側 jaAudioUrl と同一規則

const d = JSON.parse(fs.readFileSync(path.join(root, 'src/data/ebi_dialogues.json'), 'utf8'));
for (const k of ['greeting', 'start', 'listenIntro']) addJa(d[k]);
for (const k of ['quizIntro', 'correct', 'wrong']) d[k].forEach(addJa);
for (let n = d.comboRange[0]; n <= d.comboRange[1]; n++) addJa(d.comboTemplate.replace('{n}', String(n)));
Object.values(d.rank).forEach(addJa);

const qdir = path.join(root, 'src/data/questions');
for (const f of fs.readdirSync(qdir).filter((f) => f.endsWith('.json')).sort()) {
  for (const q of JSON.parse(fs.readFileSync(path.join(qdir, f), 'utf8'))) {
    add(`public/audio/en/${q.id}.mp3`, q.audioTextEn, 'en');
    addJa(q.explanationJa);
    for (const k of ['ebiDialogueIntroJa', 'ebiDialogueCorrectJa', 'ebiDialogueWrongJa']) if (q[k]) addJa(q[k]);
  }
}

// ---- 差分判定 ----
const stamp = (text) => sha(`${MODEL}|${VOICE}|${INSTR}|${text}`);
const todo = [...jobs].filter(([rel, j]) => force || cache[rel] !== stamp(j.text) || !fs.existsSync(path.join(root, rel)));
const skipped = jobs.size - todo.length;

if (dry) { console.log(`Dry-run: total ${jobs.size}, to generate ${todo.length}, skipped ${skipped}`); process.exit(0); }
if (todo.length && !process.env.OPENAI_API_KEY) {
  console.log(`Generated: 0, Skipped: ${skipped}, Failed: ${todo.length}`);
  console.log('OPENAI_API_KEY が未設定です（--dry-run で対象数のみ確認できます）');
  process.exit(1);
}

let generated = 0;
const failed = [];
for (const [rel, j] of todo) {
  try {
    const res = await fetch(`${process.env.OPENAI_BASE_URL || 'https://api.openai.com'}/v1/audio/speech`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${process.env.OPENAI_API_KEY}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: MODEL, voice: VOICE, input: j.text, instructions: INSTR, response_format: 'mp3' }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const out = path.join(root, rel);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, Buffer.from(await res.arrayBuffer()));
    cache[rel] = stamp(j.text);
    fs.writeFileSync(cacheFile, JSON.stringify(cache, null, 1)); // 途中失敗しても進捗を残す
    generated++;
  } catch (e) { failed.push(`${rel}: ${e.message}`); }
}
console.log(`Generated: ${generated}, Skipped: ${skipped}, Failed: ${failed.length}`);
for (const f of failed) console.log(f);
process.exit(failed.length ? 1 : 0);
