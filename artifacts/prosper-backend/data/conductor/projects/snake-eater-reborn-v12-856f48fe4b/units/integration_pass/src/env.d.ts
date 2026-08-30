/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly GAME_WIDTH?: string;
  readonly GAME_HEIGHT?: string;
  readonly GAME_BACKGROUND?: string;
  readonly DEBUG?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}