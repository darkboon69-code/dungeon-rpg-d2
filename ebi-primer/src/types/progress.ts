export interface HistoryEntry { date: string; score: number; total: number; maxCombo: number; mode: string }
export interface Progress {
  wrong: Record<string, number>; // 苦手問題ID -> 誤答回数
  history: HistoryEntry[];       // 新しい順・最大30件
  settings: { muted: boolean; enRate: number };
}
