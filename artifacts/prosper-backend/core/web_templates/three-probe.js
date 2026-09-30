// Pipeline-owned wrapper around three: the import map points 'three' here, so every WebGLRenderer a unit
// creates reports its state to the play gate (window.__prosper) without the unit calling anything.
// Units still mark controllable or hostile objects with mesh.userData.body = true.
import { installProbe } from './prosper-probe.js';
import * as T from 'three-real';
import { WebGLRenderer as BaseRenderer } from 'three-real';

export * from 'three-real';
export class WebGLRenderer extends BaseRenderer {
  constructor(options) { super(options); installProbe(this); }
}
// `import THREE from 'three'` (a default import) gets the library with our renderer in place
export default { ...T, WebGLRenderer };
