import {getStaticFiles, staticFile} from 'remotion';

export const AUDIO_FILES = {
  bed: 'audio/bed.mp3',
  tick: 'audio/tick.wav',
  click: 'audio/click.wav',
} as const;

export type AudioAssets = {
  bed?: string;
  tick?: string;
  click?: string;
};

// Returns a src for each audio file that exists in public/. Missing files are undefined,
// so callers skip rendering that audio element. Nothing is downloaded.
export const useAudioAssets = (): AudioAssets => {
  const present = new Set(getStaticFiles().map((f) => f.name));
  const resolve = (name: string) => (present.has(name) ? staticFile(name) : undefined);
  return {
    bed: resolve(AUDIO_FILES.bed),
    tick: resolve(AUDIO_FILES.tick),
    click: resolve(AUDIO_FILES.click),
  };
};
