import type { HistoryEntry, Progress } from '../types/progress';

const KEY = 'ebi.progress.v1';
const empty = (): Progress => ({ wrong: {}, history: [], settings: { muted: false, enRate: 1 } });

export function loadProgress(): Progress {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return empty();
    const p = JSON.parse(raw) as Partial<Progress>;
    return { ...empty(), ...p, settings: { ...empty().settings, ...p.settings } };
  } catch { return empty(); }
}
function save(p: Progress) { try { localStorage.setItem(KEY, JSON.stringify(p)); } catch { /* 容量/プライベートモード */ } }

/** 誤答は苦手リストへ追加、正解した苦手問題はリストから外す */
export function recordAnswer(id: string, correct: boolean) {
  const p = loadProgress();
  if (correct) delete p.wrong[id]; else p.wrong[id] = (p.wrong[id] ?? 0) + 1;
  save(p);
}
export function recordSession(e: HistoryEntry) {
  const p = loadProgress();
  p.history = [e, ...p.history].slice(0, 30);
  save(p);
}
export function wrongIds(): string[] { return Object.keys(loadProgress().wrong); }
export function saveSettings(s: Partial<Progress['settings']>) {
  const p = loadProgress(); p.settings = { ...p.settings, ...s }; save(p);
}
export const exportJson = (): string => JSON.stringify(loadProgress(), null, 2);
export function importJson(text: string): boolean {
  try {
    const p = JSON.parse(text) as Progress;
    if (typeof p !== 'object' || !p || typeof p.wrong !== 'object' || !Array.isArray(p.history)) return false;
    save({ ...empty(), ...p });
    return true;
  } catch { return false; }
}
