import type { Question } from '../../types/question';
import quiz01 from './quiz_01.json';
import quiz02 from './quiz_02.json';
import quiz03 from './quiz_03.json';
import quiz04 from './quiz_04.json';
import listen01 from './listen_01.json';
/** 全50問（4択40 + リスニング10） */
export const allQuestions: Question[] = [...quiz01, ...quiz02, ...quiz03, ...quiz04, ...listen01] as Question[];
