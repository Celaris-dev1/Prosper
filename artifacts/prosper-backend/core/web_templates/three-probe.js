// Pipeline-owned wrapper around three: the import map points 'three' here, so every WebGLRenderer a unit
// creates reports its state to the play gate (window.__prosper) without the unit calling anything.
// Units still mark controllable or hostile objects with mesh.userData.body = true.
// installLook adds the pipeline's visual baseline (tone mapping, sky, env light, soft shadows, post on high tier).
import { installProbe } from './prosper-probe.js';
import { installLook } from './look-kit.js';
import * as T from 'three-real';
import { WebGLRenderer as BaseRenderer } from 'three-real';

export * from 'three-real';
export class WebGLRenderer extends BaseRenderer {
  // probe first, then the look kit wraps it: the look kit's own composer passes reach the probe as non-game renders
  constructor(options) { super(options); installProbe(this); installLook(this); }
}
// `import THREE from 'three'` (a default import) gets the library with our renderer in place
export default { ...T, WebGLRenderer };
