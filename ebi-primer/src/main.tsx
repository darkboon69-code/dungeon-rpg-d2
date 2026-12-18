import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import './styles.css';
import { audioEngine } from './services/audioEngine';
import { loadProgress } from './services/storageService';
{ const s = loadProgress().settings; audioEngine.muted = s.muted; audioEngine.enRate = s.enRate; }
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
