import { useEffect, useRef, useState } from 'react';
import { audioEngine } from '../services/audioEngine';
import type { Mouth } from '../types/question';
import closedImg from '../assets/ebi/ebi_mouth_closed.jpg';
import halfImg from '../assets/ebi/ebi_mouth_half.jpg';
import openImg from '../assets/ebi/ebi_mouth_open.jpg';

const SRC: Record<Mouth, string> = { closed: closedImg, half: halfImg, open: openImg };
const ORDER: Mouth[] = ['closed', 'half', 'open'];

/** 3枚を同一コンテナに重ね、opacity のみ切替（src書き換え禁止・ちらつきゼロ） */
export function EbiCharacter() {
  const [mouth, setMouth] = useState<Mouth>('closed');
  const [speaking, setSpeaking] = useState(false);
  const idle = useRef<number>(0);
  useEffect(() => {
    ORDER.forEach((m) => { const i = new Image(); i.src = SRC[m]; void i.decode().catch(() => undefined); });
    return audioEngine.onMouth((m) => {
      setMouth(m);
      setSpeaking(true);
      window.clearTimeout(idle.current);
      idle.current = window.setTimeout(() => setSpeaking(false), 400);
    });
  }, []);
  return (
    <div className={`ebi ${speaking ? 'ebi-speaking' : ''}`} aria-label="エビ・プライマー">
      <div className="ebi-breath">
        {ORDER.map((m) => (
          <img key={m} src={SRC[m]} alt="" draggable={false} style={{ opacity: mouth === m ? 1 : 0 }} />
        ))}
      </div>
    </div>
  );
}
