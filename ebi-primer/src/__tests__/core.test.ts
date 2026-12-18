import { beforeEach, describe, expect, it } from 'vitest';
import { allQuestions } from '../data/questions';
import { selectQuestions } from '../services/quizSelector';
import { rankOf, sessionReducer, emptySession } from '../types/session';
import * as store from '../services/storageService';

const mem = new Map<string, string>();
(globalThis as unknown as { localStorage: Storage }).localStorage = {
  getItem: (k) => mem.get(k) ?? null, setItem: (k, v) => void mem.set(k, v), removeItem: (k) => void mem.delete(k),
  clear: () => mem.clear(), key: () => null, length: 0,
} as Storage;

describe('questions', () => {
  it('has 50 questions: 40 quiz + 10 listening, unique ids', () => {
    expect(allQuestions).toHaveLength(50);
    expect(allQuestions.filter((q) => q.mode === 'quiz')).toHaveLength(40);
    expect(new Set(allQuestions.map((q) => q.id)).size).toBe(50);
  });
});
describe('selectQuestions', () => {
  it('picks 10 unique questions with 4 choices and one correct', () => {
    const s = selectQuestions(allQuestions, 'mix');
    expect(s).toHaveLength(10);
    expect(new Set(s.map((q) => q.id)).size).toBe(10);
    s.forEach((q) => expect(q.choices.filter((c) => c.isCorrect)).toHaveLength(1));
  });
  it('filters by mode and by id list', () => {
    expect(selectQuestions(allQuestions, 'listening').every((q) => q.mode === 'listening')).toBe(true);
    expect(selectQuestions(allQuestions, 'review', 10, ['Q-001', 'L-001']).map((q) => q.id).sort()).toEqual(['L-001', 'Q-001']);
  });
});
describe('session', () => {
  it('ranks', () => { expect([10, 9, 8, 7, 6, 5, 0].map(rankOf)).toEqual(['S', 'A', 'A', 'B', 'B', 'C', 'C']); });
  it('tracks combo', () => {
    let s = sessionReducer(emptySession, { type: 'start', questions: [] });
    for (const c of [true, true, false, true]) s = sessionReducer(s, { type: 'answer', record: { questionId: 'x', choiceId: 'c1', correct: c } });
    expect([s.combo, s.maxCombo]).toEqual([1, 2]);
  });
});
describe('storage', () => {
  beforeEach(() => mem.clear());
  it('records wrong answers and clears them when answered correctly', () => {
    store.recordAnswer('Q-001', false); store.recordAnswer('Q-001', false);
    expect(store.loadProgress().wrong['Q-001']).toBe(2);
    store.recordAnswer('Q-001', true);
    expect(store.wrongIds()).toEqual([]);
  });
  it('keeps at most 30 history entries and round-trips export/import', () => {
    for (let i = 0; i < 35; i++) store.recordSession({ date: String(i), score: 5, total: 10, maxCombo: 1, mode: 'mix' });
    expect(store.loadProgress().history).toHaveLength(30);
    const json = store.exportJson(); mem.clear();
    expect(store.importJson(json)).toBe(true);
    expect(store.loadProgress().history).toHaveLength(30);
    expect(store.importJson('not json')).toBe(false);
  });
});
