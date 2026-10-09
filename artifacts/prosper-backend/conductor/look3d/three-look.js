// Pipeline-owned: the import map points 'three' here. Every WebGLRenderer a unit creates gets the template look
// (look-boost.js) on top of the play-gate probe. Units import 'three' as usual and never touch this file.
import * as T from '__BASE__';
import { boost } from './look-boost.js';

export * from '__BASE__';
export class WebGLRenderer extends T.WebGLRenderer {
  constructor(options) { super(options); boost(this); }
}
export default { ...(T.default || T), WebGLRenderer };
