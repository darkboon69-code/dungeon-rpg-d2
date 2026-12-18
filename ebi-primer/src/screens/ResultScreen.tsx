import { useEffect } from 'react';
import type { Session } from '../types/session';
import { rankOf } from '../types/session';
import { audioEngine } from '../services/audioEngine';
import { ebiLines } from '../data/ebi_lines';
import { EbiCharacter } from '../components/EbiCharacter';
import { SpeechBubble } from '../components/SpeechBubble';

interface Props { session: Session; onRetry: () => void; onReview: () => void; onHome: () => void }
export function ResultScreen({ session, onRetry, onReview, onHome }: Props) {
  const total = session.questions.length;
  const score = session.answers.filter((a) => a.correct).length;
  const rank = rankOf(total === 10 ? score : Math.round((score / total) * 10));
  const wrong = session.answers.filter((a) => !a.correct).map((a) => session.questions.find((q) => q.id === a.questionId)!);
  useEffect(() => {
    void audioEngine.speak(ebiLines.rank[rank], { lang: 'ja' });
    return () => audioEngine.stop();
  }, [rank]);
  return (
    <main className="screen result">
      <EbiCharacter />
      <SpeechBubble text={ebiLines.rank[rank]} />
      <div className="card score">
        <div className={`rank rank-${rank}`}>{rank}</div>
        <p className="big">{score} / {total}</p>
        <p>正答率 {Math.round((score / total) * 100)}% ／ 最大コンボ {session.maxCombo}</p>
      </div>
      {wrong.length > 0 && (
        <section className="card">
          <h2>まちがえた問題</h2>
          <ul className="wrongList">
            {wrong.map((q) => (
              <li key={q.id}><b lang="en">{q.transcriptEn}</b><br />{q.transcriptJa}<br /><small>{q.explanationJa}</small></li>
            ))}
          </ul>
        </section>
      )}
      <div className="row">
        <button className="btn primary" onClick={onRetry}>もう一度10問プレイ</button>
        {wrong.length > 0 && <button className="btn" onClick={onReview}>間違えた問題だけ復習</button>}
        <button className="btn" onClick={onHome}>ホームへ</button>
      </div>
    </main>
  );
}
