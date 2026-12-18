import { useCallback, useEffect, useRef, useState } from 'react';
import type { AnswerRecord, Question } from '../types/question';
import type { Session } from '../types/session';
import { audioEngine } from '../services/audioEngine';
import { ebiLines, pick } from '../data/ebi_lines';
import { EbiCharacter } from '../components/EbiCharacter';
import { SpeechBubble } from '../components/SpeechBubble';

interface Props {
  session: Session;
  onAnswer: (r: AnswerRecord) => void;
  onNext: () => void;
  onFinish: () => void;
}

export function LessonScreen({ session, onAnswer, onNext, onFinish }: Props) {
  const q: Question = session.questions[session.index];
  const total = session.questions.length;
  const [picked, setPicked] = useState<string | null>(null);
  const [line, setLine] = useState('');
  const [rate, setRate] = useState(audioEngine.enRate);
  const rateRef = useRef(rate);
  rateRef.current = rate;
  const [muted, setMuted] = useState(audioEngine.muted);
  const answered = picked !== null;
  const correctChoice = q.choices.find((c) => c.isCorrect)!;

  const playEn = useCallback(() => {
    void audioEngine.speak(q.audioTextEn, { lang: 'en', url: q.audioUrlEn, rate: rateRef.current });
  }, [q]);

  // 問題切替時：導入台詞（listeningは英語音声）
  useEffect(() => {
    setPicked(null);
    const upcoming = session.questions.slice(session.index + 1, session.index + 3).map((x) => x.audioUrlEn);
    void audioEngine.preload(upcoming);
    if (q.mode === 'listening') {
      setLine(ebiLines.listenIntro);
      void audioEngine.speakSeq([
        [ebiLines.listenIntro, { lang: 'ja' }],
        [q.audioTextEn, { lang: 'en', url: q.audioUrlEn, rate: rateRef.current }],
      ]);
    } else {
      const t = q.ebiDialogueIntroJa ?? pick(ebiLines.quizIntro);
      setLine(t);
      void audioEngine.speak(t, { lang: 'ja' });
    }
    return () => audioEngine.stop();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q.id]);

  const choose = useCallback((id: string) => {
    if (answered) return;
    const ok = q.choices.find((c) => c.id === id)!.isCorrect;
    setPicked(id);
    onAnswer({ questionId: q.id, choiceId: id, correct: ok });
    const combo = ok ? session.combo + 1 : 0;
    const t = ok
      ? (combo >= 3 ? ebiLines.combo(combo) : (q.ebiDialogueCorrectJa ?? pick(ebiLines.correct)))
      : (q.ebiDialogueWrongJa ?? pick(ebiLines.wrong));
    setLine(t);
    void audioEngine.speakSeq([
      [t, { lang: 'ja' }],
      [q.explanationJa, { lang: 'ja' }],
      [q.audioTextEn, { lang: 'en', url: q.audioUrlEn, rate: rateRef.current }],
    ]);
  }, [answered, q, onAnswer, session.combo]);

  const last = session.index + 1 >= total;
  const next = useCallback(() => { audioEngine.stop(); last ? onFinish() : onNext(); }, [last, onFinish, onNext]);

  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      if (/^[1-4]$/.test(e.key) && !answered) choose(q.choices[Number(e.key) - 1].id);
      else if ((e.key === 'Enter' || e.key === ' ') && answered) { e.preventDefault(); next(); }
    };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  }, [answered, choose, next, q]);

  return (
    <main className="screen lesson">
      <header className="progress">
        <span>第 {session.index + 1} 問 / 全 {total} 問</span>
        <span>コンボ {session.combo}</span>
        <span className="ctl">
          <button className="mini" onClick={() => audioEngine.stop()} aria-label="台詞スキップ">⏭ スキップ</button>
          <button className="mini" aria-pressed={muted} onClick={() => { audioEngine.muted = !muted; if (!muted) audioEngine.stop(); setMuted(!muted); }}>{muted ? '🔇 ミュート中' : '🔊 音あり'}</button>
        </span>
      </header>
      <EbiCharacter />
      <SpeechBubble text={line} />
      <section className="card">
        <p className="prompt">{q.promptJa}</p>
        {q.mode === 'quiz' ? (
          <p className="qtext">{q.questionText}</p>
        ) : (
          <div className="audioCtl">
            <button className="btn primary" onClick={playEn}>▶ もう一度聞く</button>
            <select aria-label="再生速度" value={rate} onChange={(e) => setRate(Number(e.target.value))}>
              <option value={0.75}>0.75x</option><option value={1}>1.0x</option><option value={1.25}>1.25x</option>
            </select>
          </div>
        )}
        <div className="choices">
          {q.choices.map((c, i) => {
            const cls = !answered ? '' : c.isCorrect ? 'correct' : c.id === picked ? 'wrong' : 'dim';
            return (
              <button key={c.id} className={`choice ${cls}`} onClick={() => choose(c.id)} disabled={answered}>
                <span className="num">{i + 1}</span>{c.text}
              </button>
            );
          })}
        </div>
      </section>
      {answered && (
        <section className="card explain">
          <p className="verdict">{picked === correctChoice.id ? '⭕ 正解！' : `❌ 不正解… 正解は「${correctChoice.text}」`}</p>
          <p>{q.explanationJa}</p>
          <p className="script"><span lang="en">{q.transcriptEn}</span><br />{q.transcriptJa}</p>
          <button className="btn primary" onClick={next}>{last ? '結果を見る' : '次の問題へ'}</button>
        </section>
      )}
    </main>
  );
}
