import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// GitHub Pages 用：相対パス base、ビルド成果物はリポジトリ直下の docs/ に出力
export default defineConfig({
  base: './',
  plugins: [react()],
  build: { outDir: '../docs', emptyOutDir: true },
});
