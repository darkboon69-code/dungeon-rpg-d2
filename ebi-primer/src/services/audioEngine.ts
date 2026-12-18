import type { Mouth } from '../types/question';
import { assetUrl } from './assetUrl';

type MouthListener = (m: Mouth) => void;
interface SpeakOpts { lang: 'ja' | 'en'; url?: string; rate?: number }

const RMS_HALF = 0.03;
const RMS_OPEN = 0.11;
const MIN_HOLD_MS = 70;

/** 日本語台詞のMP3パス：SHA-256(text) の先頭12桁（scripts/generate_voices.mjs と同一規則） */
export async function jaAudioUrl(text: string): Promise<string | undefined> {
  try {
    const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
    const hex = [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, '0')).join('');
    return `/audio/ja/${hex.slice(0, 12)}.mp3`; // ルート相対。load() で assetUrl 変換
  } catch { return undefined; }
}

/** 事前生成MP3優先 + Web Speech API フォールバック。排他制御付き。 */
class AudioEngine {
  private ctx: AudioContext | null = null;
  private listeners = new Set<MouthListener>();
  private token = 0;
  private chainId = 0;
  private cleanup: (() => void) | null = null;
  private buffers = new Map<string, AudioBuffer | null>();
  muted = false;
  volume = 0.9;
  enRate = 1;

  onMouth(fn: MouthListener) { this.listeners.add(fn); return () => { this.listeners.delete(fn); }; }
  private emit(m: Mouth) { this.listeners.forEach((l) => l(m)); }

  /** ユーザー操作内で呼び、AudioContext をアンロックする（iOS対策） */
  unlock() {
    if (!this.ctx) {
      const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (AC) this.ctx = new AC();
    }
    void this.ctx?.resume();
    if ('speechSynthesis' in window) { const u = new SpeechSynthesisUtterance(''); u.volume = 0; window.speechSynthesis.speak(u); }
  }

  /** 連続再生を含めてすべて停止する */
  stop() { this.chainId++; this.halt(); }

  private halt() {
    this.token++;
    this.cleanup?.();
    this.cleanup = null;
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    this.emit('closed');
  }

  async speak(text: string, opts: SpeakOpts): Promise<void> {
    this.chainId++;
    return this.speakOne(text, opts);
  }

  /** 複数台詞を順に再生。stop()/新規 speak() で全体が中断される。 */
  async speakSeq(items: [string, SpeakOpts][]): Promise<void> {
    const id = ++this.chainId;
    for (const [t, o] of items) {
      if (id !== this.chainId) return;
      await this.speakOne(t, o);
    }
  }

  private async speakOne(text: string, opts: SpeakOpts): Promise<void> {
    this.halt();
    const my = this.token;
    if (this.muted || !text) return;
    let url = opts.url;
    if (!url && opts.lang === 'ja') url = await jaAudioUrl(text);
    if (my !== this.token) return;
    if (url) {
      const buf = await this.load(url);
      if (my !== this.token) return;
      if (buf && this.ctx) return this.playBuffer(buf, opts.rate ?? 1, my);
    }
    return this.speakSynth(text, opts.lang, opts.rate ?? 1, my);
  }

  /** 次の問題の音声を先読み（存在しなければ null を記録して以後フォールバック） */
  async preload(urls: string[]) { await Promise.all(urls.map((u) => this.load(u))); }

  private async load(url: string): Promise<AudioBuffer | null> {
    if (this.buffers.has(url)) return this.buffers.get(url)!;
    let buf: AudioBuffer | null = null;
    try {
      if (!this.ctx) this.unlock();
      if (location.protocol === 'file:') { this.buffers.set(url, null); return null; } // 単一HTML(file://)ではfetch不可→Web Speechへ
      const res = await fetch(assetUrl(url));
      const type = res.headers.get('content-type') ?? '';
      if (res.ok && type.startsWith('audio') && this.ctx) buf = await this.ctx.decodeAudioData(await res.arrayBuffer());
    } catch { buf = null; }
    this.buffers.set(url, buf);
    return buf;
  }

  // 方式A：AnalyserNode のRMSで口を駆動
  private playBuffer(buf: AudioBuffer, rate: number, my: number): Promise<void> {
    const ctx = this.ctx!;
    return new Promise((resolve) => {
      const src = ctx.createBufferSource();
      src.buffer = buf;
      src.playbackRate.value = rate;
      const gain = ctx.createGain();
      gain.gain.value = this.volume;
      const an = ctx.createAnalyser();
      an.fftSize = 1024;
      src.connect(an); an.connect(gain); gain.connect(ctx.destination);
      const data = new Float32Array(an.fftSize);
      let cur: Mouth = 'closed', since = 0;
      const timer = window.setInterval(() => {
        an.getFloatTimeDomainData(data);
        let sum = 0; for (const v of data) sum += v * v;
        const rms = Math.sqrt(sum / data.length);
        const next: Mouth = rms < RMS_HALF ? 'closed' : rms < RMS_OPEN ? 'half' : 'open';
        const now = performance.now();
        if (next !== cur && now - since >= MIN_HOLD_MS) { cur = next; since = now; this.emit(cur); }
      }, 65);
      const done = () => { window.clearInterval(timer); this.emit('closed'); resolve(); };
      src.onended = () => { if (my === this.token) { this.cleanup = null; done(); } };
      this.cleanup = () => { src.onended = null; try { src.stop(); } catch { /* noop */ } window.clearInterval(timer); resolve(); };
      src.start();
    });
  }

  private pickVoice(lang: 'ja' | 'en'): SpeechSynthesisVoice | undefined {
    const code = lang === 'ja' ? 'ja' : 'en-US';
    const vs = window.speechSynthesis.getVoices().filter((v) => v.lang.replace('_', '-').startsWith(code.slice(0, lang === 'ja' ? 2 : 5)));
    const fem = /kyoko|nanami|haruka|google|female|samantha|aria|jenny|zira|ava|allison|karen/i;
    return vs.find((v) => fem.test(v.name)) ?? vs[0];
  }

  // 方式B：Web Speech API。タイマーで口を切替、句読点・boundaryで closed を挟む。
  private speakSynth(text: string, lang: 'ja' | 'en', rate: number, my: number): Promise<void> {
    return new Promise((resolve) => {
      if (!('speechSynthesis' in window)) { resolve(); return; }
      const u = new SpeechSynthesisUtterance(text);
      u.lang = lang === 'ja' ? 'ja-JP' : 'en-US';
      u.pitch = lang === 'ja' ? 1.12 : 1.1;
      u.rate = (lang === 'ja' ? 1.02 : 0.98) * rate;
      u.volume = this.volume;
      const v = this.pickVoice(lang); if (v) u.voice = v;
      const base = 95 / u.rate;
      let step = 0, timer = 0, failsafe = 0, finished = false;
      const finish = () => {
        if (finished) return; finished = true;
        window.clearInterval(timer); window.clearTimeout(failsafe);
        this.emit('closed'); resolve();
      };
      const pauseClosed = () => { this.emit('closed'); step = 0; };
      u.onstart = () => {
        timer = window.setInterval(() => { step++; this.emit(step % 3 === 1 ? 'open' : 'half'); }, base);
      };
      u.onboundary = (e) => { const ch = text[e.charIndex] ?? ''; if (e.name === 'word' && /[\s、。,.!?！？]/.test(ch)) { pauseClosed(); } };
      u.onend = u.onerror = () => { if (my === this.token) { this.cleanup = null; } finish(); };
      this.cleanup = () => { u.onend = u.onerror = null; finish(); };
      failsafe = window.setTimeout(() => { window.speechSynthesis.cancel(); finish(); }, text.length * 180 + 2000);
      window.speechSynthesis.speak(u);
    });
  }
}
export const audioEngine = new AudioEngine();
