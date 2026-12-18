export type Mode = 'quiz' | 'listening';
export interface Choice { id: string; text: string; isCorrect: boolean }
export interface Question {
  id: string;
  mode: Mode;
  unit: string;
  grade?: 1 | 2 | 3;
  difficulty: 1 | 2 | 3;
  promptJa: string;
  questionText: string | null;
  audioTextEn: string;
  audioUrlEn: string;
  transcriptEn: string;
  transcriptJa: string;
  choices: Choice[];
  explanationJa: string;
  ebiDialogueIntroJa?: string;
  ebiDialogueCorrectJa?: string;
  ebiDialogueWrongJa?: string;
}
export type Mouth = 'closed' | 'half' | 'open';
export type PlayMode = 'mix' | 'quiz' | 'listening' | 'review';
export interface AnswerRecord { questionId: string; choiceId: string; correct: boolean }
