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
import {Captions} from './Captions';

// Scene timing in frames at 30 fps (1800 total = 60 s).
// Each scene starts on a beat of the 103.4 BPM bed (public/audio/beats.json).
export const SCENES = {
  hook: {from: 0, dur: 125},
  oldWay: {from: 125, dur: 137},
  wordmark: {from: 262, dur: 102},
  prompt: {from: 364, dur: 240},
  pipeline: {from: 604, dur: 284},
  footage: {from: 888, dur: 365},
  numbers: {from: 1253, dur: 250},
  ownership: {from: 1503, dur: 149},
  end: {from: 1652, dur: 148},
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
      <Captions />
      {audio.bed ? <Audio src={audio.bed} volume={1} /> : null}
    </AbsoluteFill>
  );
};
