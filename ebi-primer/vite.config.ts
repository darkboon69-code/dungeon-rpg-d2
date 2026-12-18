import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { viteSingleFile } from 'vite-plugin-singlefile';

export default defineConfig(({ mode }) => {
  // 単一HTML版（iPhone保存・オフライン用）：vite build --mode single → dist-single/index.html
  if (mode === 'single') {
    return {
      base: './',
      plugins: [react(), viteSingleFile()],
      build: { outDir: 'dist-single', emptyOutDir: true },
    };
  }
  // GitHub Pages 用：相対パス base、成果物はリポジトリ直下の docs/
  return {
    base: './',
    plugins: [react()],
    build: { outDir: '../docs', emptyOutDir: true },
  };
});
