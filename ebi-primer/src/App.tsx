import { useCallback, useReducer, useState } from 'react';
import type { AnswerRecord, PlayMode } from './types/question';
import { emptySession, sessionReducer } from './types/session';
import { allQuestions } from './data/questions';
import { selectQuestions } from './services/quizSelector';
import { HomeScreen } from './screens/HomeScreen';
import { LessonScreen } from './screens/LessonScreen';
import { ResultScreen } from './screens/ResultScreen';
import { audioEngine } from './services/audioEngine';

type Screen = 'home' | 'lesson' | 'result';
const counts = {
  quiz: allQuestions.filter((q) => q.mode === 'quiz').length,
  listening: allQuestions.filter((q) => q.mode === 'listening').length,
};

export default function App() {
  const [screen, setScreen] = useState<Screen>('home');
  const [mode, setMode] = useState<PlayMode>('mix');
  const [session, dispatch] = useReducer(sessionReducer, emptySession);

  const start = useCallback((m: PlayMode) => {
    setMode(m);
    dispatch({ type: 'start', questions: selectQuestions(allQuestions, m) });
    setScreen('lesson');
  }, []);
  const onAnswer = useCallback((record: AnswerRecord) => dispatch({ type: 'answer', record }), []);
  const onNext = useCallback(() => dispatch({ type: 'next' }), []);
  const onFinish = useCallback(() => setScreen('result'), []);
  const home = useCallback(() => { audioEngine.stop(); setScreen('home'); }, []);

  if (screen === 'lesson' && session.questions.length > 0)
    return <LessonScreen session={session} onAnswer={onAnswer} onNext={onNext} onFinish={onFinish} />;
  if (screen === 'result') return <ResultScreen session={session} onRetry={() => start(mode)} onHome={home} />;
  return <HomeScreen onStart={start} counts={counts} />;
}
