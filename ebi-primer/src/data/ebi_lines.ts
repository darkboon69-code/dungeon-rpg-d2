import type { Rank } from '../types/session';
import d from './ebi_dialogues.json';
export const ebiLines = {
  greeting: d.greeting,
  start: d.start,
  quizIntro: d.quizIntro,
  listenIntro: d.listenIntro,
  correct: d.correct,
  wrong: d.wrong,
  combo: (n: number) => d.comboTemplate.replace('{n}', String(Math.min(n, d.comboRange[1]))),
  rank: d.rank as Record<Rank, string>,
};
export const pick = <T,>(arr: readonly T[]): T => arr[Math.floor(Math.random() * arr.length)];
