import { useState } from 'react';
import type { PlayMode } from '../types/question';
import { audioEngine } from '../services/audioEngine';
import { ebiLines } from '../data/ebi_lines';
import { EbiCharacter } from '../components/EbiCharacter';
import { SpeechBubble } from '../components/SpeechBubble';

interface Props { onStart: (mode: PlayMode) => void; counts: { quiz: number; listening: number } }
export function HomeScreen({ onStart, counts }: Props) {
  const [muted, setMuted] = useState(audioEngine.muted);
  const [rate, setRate] = useState(audioEngine.enRate);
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
      <div className="settings">
        <label><input type="checkbox" checked={muted} onChange={(e) => { audioEngine.muted = e.target.checked; setMuted(e.target.checked); }} /> ミュート</label>
        <label>リスニング初期速度
          <select value={rate} onChange={(e) => { audioEngine.enRate = Number(e.target.value); setRate(Number(e.target.value)); }}>
            <option value={0.75}>0.75x</option><option value={1}>1.0x</option><option value={1.25}>1.25x</option>
          </select>
        </label>
      </div>
    </main>
  );
}
