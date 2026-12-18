/** '/audio/en/x.mp3' のようなルート相対パスを、Vite の base（'./' 等）に従う URL に変換する */
export const assetUrl = (p: string): string => import.meta.env.BASE_URL + p.replace(/^\//, '');
