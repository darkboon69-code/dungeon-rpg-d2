import { useRef, useState } from 'react';
import { exportJson, importJson, loadProgress, saveSettings } from '../services/storageService';
import type { PlayMode } from '../types/question';
import { audioEngine } from '../services/audioEngine';
import { ebiLines } from '../data/ebi_lines';
import { EbiCharacter } from '../components/EbiCharacter';
import { SpeechBubble } from '../components/SpeechBubble';

interface Props { onStart: (mode: PlayMode) => void; counts: { quiz: number; listening: number } }
export function HomeScreen({ onStart, counts }: Props) {
  const [prog, setProg] = useState(loadProgress);
  const [muted, setMuted] = useState(audioEngine.muted);
  const [rate, setRate] = useState(audioEngine.enRate);
  const [msg, setMsg] = useState('');
  const fileRef = useRef<HTMLInputElement>(null);
  const wrongCount = Object.keys(prog.wrong).length;
  const best = prog.history.reduce((m, h) => Math.max(m, h.score), 0);
  const download = () => {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([exportJson()], { type: 'application/json' }));
    a.download = 'ebi-primer-progress.json'; a.click(); URL.revokeObjectURL(a.href);
  };
  const upload = async (f?: File) => {
    if (!f) return;
    const ok = importJson(await f.text());
    setMsg(ok ? '学習記録を読み込みました。' : '読み込めませんでした（形式が違います）。');
    if (ok) setProg(loadProgress());
  };
  const start = (mode: PlayMode) => {
    audioEngine.unlock();
    onStart(mode);
  };
  return (
    <main className="screen home">
      <EbiCharacter />
      <SpeechBubble text={ebiLines.greeting} />
      <h1>エビ・プライマーの英語レッスン</h1>
      <p className="sub">全{counts.quiz + counts.listening}問からランダム10問。中学1〜3年生レベル。</p>
      <button className="btn primary" onClick={() => start('mix')}>レッスン開始（ランダム10問）</button>
      <div className="row">
        <button className="btn" onClick={() => start('quiz')} disabled={counts.quiz === 0}>4択英語のみ</button>
        <button className="btn" onClick={() => start('listening')} disabled={counts.listening === 0}>リスニングのみ</button>
      </div>
      <button className="btn" onClick={() => start('review')} disabled={wrongCount === 0}>苦手復習（{wrongCount}問）</button>
      {prog.history.length > 0 && (
        <section className="card history">
          <h2>これまでの記録</h2>
          <p>プレイ {prog.history.length} 回 ／ 最高 {best}/10</p>
          <ul>{prog.history.slice(0, 5).map((h) => (<li key={h.date}>{new Date(h.date).toLocaleDateString('ja-JP')} — {h.score}/{h.total}（コンボ {h.maxCombo}）</li>))}</ul>
        </section>
      )}
      <div className="settings">
        <label><input type="checkbox" checked={muted} onChange={(e) => { audioEngine.muted = e.target.checked; setMuted(e.target.checked); saveSettings({ muted: e.target.checked }); }} /> ミュート</label>
        <label>リスニング初期速度
          <select value={rate} onChange={(e) => { audioEngine.enRate = Number(e.target.value); setRate(Number(e.target.value)); saveSettings({ enRate: Number(e.target.value) }); }}>
            <option value={0.75}>0.75x</option><option value={1}>1.0x</option><option value={1.25}>1.25x</option>
          </select>
        </label>
      </div>
      <div className="settings">
        <button className="mini" onClick={download}>記録を書き出す</button>
        <button className="mini" onClick={() => fileRef.current?.click()}>記録を読み込む</button>
        <input ref={fileRef} type="file" accept="application/json" hidden onChange={(e) => { void upload(e.target.files?.[0]); e.target.value = ''; }} />
      </div>
      {msg && <p className="sub">{msg}</p>}
    </main>
  );
}
