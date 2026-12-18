import type { PlayMode, Question } from '../types/question';
export function shuffle<T>(arr: readonly T[]): T[] {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
/** 重複なしで最大10問を抽出し、選択肢をシャッフルして返す */
export function selectQuestions(all: Question[], mode: PlayMode, count = 10, only?: string[]): Question[] {
  let pool = all;
  if (only) pool = all.filter((q) => only.includes(q.id));
  else if (mode !== 'mix') pool = all.filter((q) => q.mode === mode);
  return shuffle(pool).slice(0, count).map((q) => ({ ...q, choices: shuffle(q.choices) }));
}
