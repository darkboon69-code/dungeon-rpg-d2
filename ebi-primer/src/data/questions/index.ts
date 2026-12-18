import type { Question } from '../../types/question';
// Phase 1: 仮データ（quiz 8 + listening 2）。Phase 3 で quiz_02〜04 を追加して全50問にする。
import quiz01 from './quiz_01.json';
import listen01 from './listen_01.json';
export const allQuestions: Question[] = [...quiz01, ...listen01] as Question[];
