// Model, texture and audio loading with progress, scale normalisation and graceful failure.
//
// A model that fails to load never breaks the game: `model()` returns a visible placeholder box of the requested
// size and records the failure in `assets.failed` (the play gate and the console both surface it).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';

export class Assets {
  constructor(base = '') {
    this.base = base;
    this.loader = new GLTFLoader();
    this.gltf = new Map();          // name -> parsed gltf (shared geometry/materials)
    this.textures = new Map();
    this.failed = [];
    this._tex = new THREE.TextureLoader();
  }

  url(path) { return /^(https?:|data:|blob:|\/)/.test(path) ? path : this.base + path; }

  // manifest: { models: { name: 'assets3d/x.glb' }, textures: { name: 'assets3d/t.png' } }
  async load(manifest = {}, onProgress = () => {}) {
    const jobs = [
      ...Object.entries(manifest.models || {}).map(([n, p]) => () => this._model(n, p)),
      ...Object.entries(manifest.textures || {}).map(([n, p]) => () => this._texture(n, p)),
    ];
    let done = 0;
    await Promise.all(jobs.map((j) => j().finally(() => onProgress(++done / Math.max(1, jobs.length)))));
    return this;
  }

  async _model(name, path) {
    try { this.gltf.set(name, await this.loader.loadAsync(this.url(path))); }
    catch (e) { this.failed.push({ name, path, error: String(e && e.message || e) }); console.warn('[assets] model failed:', name, path); }
  }

  async _texture(name, path) {
    try {
      const t = await this._tex.loadAsync(this.url(path));
      t.colorSpace = THREE.SRGBColorSpace;
      this.textures.set(name, t);
    } catch (e) { this.failed.push({ name, path, error: String(e && e.message || e) }); }
  }

  has(name) { return this.gltf.has(name); }

  // A fresh, independent copy of a loaded model, scaled so its height (or longest side) equals `size` and with its
  // pivot at the bottom centre (so `position.y = ground` stands it on the floor).
  model(name, { height, length, scale, pivot = 'bottom', shadows = true, tint, body } = {}) {
    const g = this.gltf.get(name);
    const holder = new THREE.Group();
    holder.name = name;
    let obj;
    if (!g) {
      const s = height || length || 1;
      obj = new THREE.Mesh(new THREE.BoxGeometry(s, s, s), new THREE.MeshStandardMaterial({ color: 0xff00ff, wireframe: true }));
      obj.position.y = s / 2;
      holder.userData.placeholder = true;
    } else {
      obj = cloneSkinned(g.scene);
      obj.traverse((o) => {
        if (o.isMesh) {
          o.castShadow = shadows; o.receiveShadow = shadows;
          if (tint !== undefined) { o.material = o.material.clone(); o.material.color.multiply(new THREE.Color(tint)); }
        }
      });
      const box = new THREE.Box3().setFromObject(obj);
      const size = box.getSize(new THREE.Vector3());
      let k = scale || 1;
      if (!scale && height) k = height / Math.max(1e-6, size.y);
      else if (!scale && length) k = length / Math.max(1e-6, Math.max(size.x, size.y, size.z));
      obj.scale.multiplyScalar(k);
      const b2 = new THREE.Box3().setFromObject(obj);
      const c = b2.getCenter(new THREE.Vector3());
      obj.position.x -= c.x; obj.position.z -= c.z;
      obj.position.y -= pivot === 'bottom' ? b2.min.y : pivot === 'center' ? c.y : 0;
    }
    holder.add(obj);
    if (body) holder.userData.body = true;                     // the 3D play gate counts these as controllable/hostile bodies
    holder.userData.animations = g ? g.animations : [];
    return holder;
  }

  // Animation helper: { mixer, play(name, {loop, fade}) , update(dt) } for a model returned by model().
  animator(holder) {
    const clips = holder.userData.animations || [];
    const mixer = new THREE.AnimationMixer(holder);
    const actions = new Map(clips.map((c) => [c.name.toLowerCase(), mixer.clipAction(c)]));
    let current = null;
    return {
      mixer, names: [...actions.keys()],
      play(name, { loop = true, fade = 0.15, speed = 1 } = {}) {
        const key = [...actions.keys()].find((k) => k === name.toLowerCase()) || [...actions.keys()].find((k) => k.includes(name.toLowerCase()));
        const next = key && actions.get(key);
        if (!next || next === current) return !!next;
        next.reset().setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce, Infinity);
        next.clampWhenFinished = !loop; next.timeScale = speed;
        if (current) current.crossFadeTo(next, fade, false);
        next.play(); current = next;
        return true;
      },
      update(dt) { mixer.update(dt); },
    };
  }

  // Bounding-box helper for collision: { halfX, height, halfZ } of a loaded or placeholder model.
  bounds(holder) {
    const b = new THREE.Box3().setFromObject(holder);
    const s = b.getSize(new THREE.Vector3());
    return { halfX: s.x / 2, height: s.y, halfZ: s.z / 2 };
  }
}
