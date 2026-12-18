import type { AnswerRecord, Question } from './question';
export interface Session {
  questions: Question[];
  index: number;
  answers: AnswerRecord[];
  combo: number;
  maxCombo: number;
}
export type SessionAction =
  | { type: 'start'; questions: Question[] }
  | { type: 'answer'; record: AnswerRecord }
  | { type: 'next' };
export const emptySession: Session = { questions: [], index: 0, answers: [], combo: 0, maxCombo: 0 };
export function sessionReducer(s: Session, a: SessionAction): Session {
  switch (a.type) {
    case 'start':
      return { ...emptySession, questions: a.questions };
    case 'answer': {
      const combo = a.record.correct ? s.combo + 1 : 0;
      return { ...s, answers: [...s.answers, a.record], combo, maxCombo: Math.max(s.maxCombo, combo) };
    }
    case 'next':
      return { ...s, index: s.index + 1 };
  }
}
export type Rank = 'S' | 'A' | 'B' | 'C';
export const rankOf = (n: number): Rank => (n >= 10 ? 'S' : n >= 8 ? 'A' : n >= 6 ? 'B' : 'C');
