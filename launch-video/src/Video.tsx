import {AbsoluteFill, Audio, Sequence} from 'remotion';
import {Background} from './Background';
import {useAudioAssets} from './audio';
import {Hook} from './scenes/Hook';
import {OldWay} from './scenes/OldWay';
import {Wordmark} from './scenes/Wordmark';
import {Prompt} from './scenes/Prompt';
import {Pipeline} from './scenes/Pipeline';
import {Footage} from './scenes/Footage';
import {Numbers} from './scenes/Numbers';
import {Ownership} from './scenes/Ownership';
import {End} from './scenes/End';

// Scene timing in frames at 30 fps (1800 total = 60 s).
export const SCENES = {
  hook: {from: 0, dur: 120},        // 0-4 s
  oldWay: {from: 120, dur: 150},    // 4-9 s
  wordmark: {from: 270, dur: 90},   // 9-12 s
  prompt: {from: 360, dur: 240},    // 12-20 s
  pipeline: {from: 600, dur: 300},  // 20-30 s
  footage: {from: 900, dur: 360},   // 30-42 s
  numbers: {from: 1260, dur: 240},  // 42-50 s
  ownership: {from: 1500, dur: 150}, // 50-55 s
  end: {from: 1650, dur: 150},      // 55-60 s
} as const;

export const ProsperLaunch = () => {
  const audio = useAudioAssets();
  return (
    <AbsoluteFill style={{backgroundColor: '#000'}}>
      <Background />
      <Sequence from={SCENES.hook.from} durationInFrames={SCENES.hook.dur}>
        <Hook />
      </Sequence>
      <Sequence from={SCENES.oldWay.from} durationInFrames={SCENES.oldWay.dur}>
        <OldWay />
      </Sequence>
      <Sequence from={SCENES.wordmark.from} durationInFrames={SCENES.wordmark.dur}>
        <Wordmark />
      </Sequence>
      <Sequence from={SCENES.prompt.from} durationInFrames={SCENES.prompt.dur}>
        <Prompt />
      </Sequence>
      <Sequence from={SCENES.pipeline.from} durationInFrames={SCENES.pipeline.dur}>
        <Pipeline />
      </Sequence>
      <Sequence from={SCENES.footage.from} durationInFrames={SCENES.footage.dur}>
        <Footage />
      </Sequence>
      <Sequence from={SCENES.numbers.from} durationInFrames={SCENES.numbers.dur}>
        <Numbers />
      </Sequence>
      <Sequence from={SCENES.ownership.from} durationInFrames={SCENES.ownership.dur}>
        <Ownership />
      </Sequence>
      <Sequence from={SCENES.end.from} durationInFrames={SCENES.end.dur}>
        <End />
      </Sequence>
      {audio.bed ? <Audio src={audio.bed} volume={0.5} /> : null}
    </AbsoluteFill>
  );
};
