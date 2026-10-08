import {Composition} from 'remotion';
import {ProsperLaunch} from './Video';

export const RemotionRoot = () => (
  <Composition
    id="ProsperLaunch"
    component={ProsperLaunch}
    durationInFrames={1800}
    fps={30}
    width={1920}
    height={1080}
  />
);
