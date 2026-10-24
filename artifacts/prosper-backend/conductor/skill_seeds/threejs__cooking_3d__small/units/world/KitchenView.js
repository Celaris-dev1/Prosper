// The kitchen drawn from a Kitchen (kitchen/Kitchen.js): a tiled floor and back walls, Kenney furniture-kit counters,
// stoves and bin, crates of food-kit ingredients, whatever sits on each counter (rebuilt only when it changes), plated
// dishes that turn into the finished food model, chop and cook progress bars, steam and smoke, the faced-tile
// highlight, and the chef with walk, idle, carry and chop animations. It never changes the Kitchen.
import * as THREE from 'three';
import { RECIPES } from '../kitchen/Kitchen.js';

export const TS = 1.3;
const ITEM = {
  'tomato:raw': ['tomato', 0.42], 'tomato:chopped': ['tomato-slice', 0.42], 'lettuce:raw': ['cabbage', 0.5], 'lettuce:chopped': ['cabbage', 0.45, 0.35],
  'onion:raw': ['onion', 0.42], 'onion:chopped': ['onion-half', 0.4], 'meat:raw': ['meat-patty', 0.5, 1, 0xff9a9a], 'meat:cooked': ['meat-patty', 0.5],
  'meat:burnt': ['meat-patty', 0.5, 1, 0x2a1a14], 'bun:raw': ['loaf-round', 0.5],
};
const CRATE_ITEM = { T: 'tomato:raw', L: 'lettuce:raw', O: 'onion:raw', M: 'meat:raw', B: 'bun:raw' };
const DISH_MODEL = { salad: 'salad', burger: 'burger', tburger: 'burger-cheese', deluxe: 'burger-cheese-double', onion: 'salad' };

function floorTex(a, b) {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
  g.fillStyle = a; g.fillRect(0, 0, 64, 64); g.fillStyle = b; g.fillRect(0, 0, 32, 32); g.fillRect(32, 32, 32, 32);
  g.strokeStyle = 'rgba(0,0,0,0.12)'; g.strokeRect(0.5, 0.5, 63, 63);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t;
}
function plankTex() {
  const c = document.createElement('canvas'); c.width = 64; c.height = 64; const g = c.getContext('2d');
  g.fillStyle = '#b07a46'; g.fillRect(0, 0, 64, 64); g.fillStyle = '#8a5a30';
  for (let y = 0; y < 64; y += 16) g.fillRect(0, y, 64, 2); g.fillRect(30, 0, 3, 64);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function barSprite() {
  const cv = document.createElement('canvas'); cv.width = 96; cv.height = 16; const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true })); sp.scale.set(0.95, 0.16, 1); sp.renderOrder = 20;
  return { sp, cv, tex, last: '' };
}

export class KitchenView {
  constructor(game, kitchen, { floor = ['#f4ead2', '#d9c9a3'], wall = 0xe6d5b8, chef = 'character-female-a' } = {}) {
    this.game = game; this.k = kitchen; this.root = new THREE.Group(); game.scene.add(this.root);
    this.ox = (kitchen.w - 1) / 2; this.oz = (kitchen.h - 1) / 2;
    const A = game.assets, k = kitchen;
    // floor and walls
    const ft = floorTex(...floor); ft.repeat.set(k.w + 2, k.h + 2);
    const fl = new THREE.Mesh(new THREE.PlaneGeometry((k.w + 2) * TS, (k.h + 2) * TS), new THREE.MeshStandardMaterial({ map: ft, roughness: 0.8 }));
    fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; this.root.add(fl);
    const wm = new THREE.MeshStandardMaterial({ color: wall, roughness: 0.9 });
    const back = new THREE.Mesh(new THREE.BoxGeometry((k.w + 2) * TS, 3.2, 0.3), wm); back.position.set(0, 1.6, -(k.h / 2 + 0.6) * TS); back.receiveShadow = true; this.root.add(back);
    for (const s of [-1, 1]) { const side = new THREE.Mesh(new THREE.BoxGeometry(0.3, 1.6, (k.h + 2) * TS), wm); side.position.set(s * (k.w / 2 + 0.6) * TS, 0.8, 0); this.root.add(side); }
    // a row of wall cabinets and a window on the back wall for depth
    for (let i = 1; i < k.w - 1; i += 3) { const up = A.model('kitchenCabinetUpper', { length: TS * 1.2 }); up.position.set(this.wx(i) + TS / 2, 2.3, -(k.h / 2 + 0.35) * TS); this.root.add(up); }
    // counters and stations
    this.slotMeshes = new Map(); this.bars = new Map(); this.puffs = [];
    const plank = new THREE.MeshStandardMaterial({ map: plankTex(), roughness: 0.8 });
    for (let j = 0; j < k.h; j++) for (let i = 0; i < k.w; i++) {
      const c = k.at(i, j); if (c === '.' || c === '@') continue;
      const x = this.wx(i), z = this.wz(j), face = this.faceOf(i, j);
      let m;
      if (c === 'X') { m = A.model('trashcan', { height: 1.1 }); }
      else if (c === 'S') { m = A.model('kitchenStove', { length: TS }); const pan = A.model('frying-pan', { length: TS * 0.6 }); pan.position.y = 1.18; pan.rotation.y = face; this.root.add(pan); pan.position.x = x; pan.position.z = z; }
      else if (c === 'W') { m = A.model('kitchenBar', { length: TS }); const sign = this.label('SERVE', '#ff5a3c'); sign.position.set(x, 2.1, z); this.root.add(sign); const lamp = new THREE.PointLight(0xffc46a, 6, 4); lamp.position.set(x, 2, z); this.root.add(lamp); }
      else if (CRATE_ITEM[c]) {
        m = new THREE.Group(); const box = new THREE.Mesh(new THREE.BoxGeometry(TS * 0.92, 1.0, TS * 0.92), plank); box.position.y = 0.5; box.castShadow = box.receiveShadow = true; m.add(box);
        const [name, size, sy, tint] = ITEM[CRATE_ITEM[c]];
        for (let q = 0; q < 3; q++) { const f = A.model(name, { length: size, tint }); f.scale.y *= sy || 1; f.position.set((q - 1) * 0.32, 1.0, (q % 2) * 0.15 - 0.07); f.rotation.y = q * 1.7; m.add(f); }
      } else { m = A.model('kitchenCabinet', { length: TS }); }
      if (c === 'C') { const b = A.model('cutting-board', { length: TS * 0.7 }); b.position.set(x, 1.17, z); b.rotation.y = face + Math.PI / 2; this.root.add(b); const kn = A.model('cooking-knife', { length: 0.6 }); kn.position.set(x + 0.35, 1.2, z - 0.2); this.root.add(kn); }
      if (c === 'P') for (let q = 0; q < 4; q++) { const p = A.model('plate', { length: 0.8 }); p.position.set(x, 1.17 + q * 0.07, z); this.root.add(p); }
      m.position.set(x, 0, z); m.rotation.y = face; this.root.add(m);
    }
    // faced-tile highlight
    this.hl = new THREE.Mesh(new THREE.BoxGeometry(TS * 1.02, 0.08, TS * 1.02), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.35, depthWrite: false }));
    this.root.add(this.hl);
    // chef
    this.chef = A.model(chef, { height: 1.9 }); this.chef.userData.body = true; this.root.add(this.chef);
    this.anim = A.animator(this.chef); this.animName = ''; this.held = null; this.heldSig = '';
    this.steamMat = new THREE.MeshStandardMaterial({ color: 0xffffff, transparent: true, opacity: 0.5, depthWrite: false, roughness: 1 });
    this.smokeMat = new THREE.MeshStandardMaterial({ color: 0x2a2624, transparent: true, opacity: 0.6, depthWrite: false, roughness: 1 });
    this.puffGeo = new THREE.SphereGeometry(0.18, 8, 6);
  }
  wx(i) { return (i - this.ox) * TS; }
  wz(j) { return (j - this.oz) * TS; }
  /** A counter turns its front toward the floor next to it. */
  faceOf(i, j) { for (const [di, dj] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) if (this.k.floor(i + di, j + dj)) return Math.atan2(di, dj); return 0; }
  label(text, color) {
    const cv = document.createElement('canvas'); cv.width = 256; cv.height = 64; const g = cv.getContext('2d');
    g.fillStyle = color; g.beginPath(); g.roundRect(4, 4, 248, 56, 14); g.fill(); g.fillStyle = '#fff'; g.font = 'bold 38px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 128, 34);
    const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true })); sp.scale.set(1.4, 0.35, 1); return sp;
  }
  // a model for one item, or for a plate and what is on it (a finished dish becomes the food-kit dish)
  itemMesh(it) {
    const A = this.game.assets;
    if (it.plate) {
      const g = new THREE.Group(), p = A.model('plate', { length: 0.8 }); g.add(p);
      const done = Object.entries(RECIPES).find(([, r]) => r.items.length === it.plate.length && r.items.every((x) => it.plate.some((y) => `${y.kind}:${y.state}` === x)));
      if (done) { const d = A.model(DISH_MODEL[done[0]], { length: 0.62 }); d.position.y = 0.08; g.add(d); }
      else it.plate.forEach((y, n) => { const m = this.itemMesh(y); m.scale.multiplyScalar(0.8); m.position.set((n % 2 - 0.5) * 0.3, 0.07 + Math.floor(n / 2) * 0.1, (Math.floor(n / 2) - 0.5) * 0.2); g.add(m); });
      return g;
    }
    const [name, size, sy, tint] = ITEM[`${it.kind}:${it.state}`] || ['tomato', 0.4];
    const m = A.model(name, { length: size, tint }); m.scale.y *= sy || 1; return m;
  }
  sig(it) { return !it ? '' : it.plate ? 'P[' + it.plate.map((y) => y.kind + y.state).join(',') + ']' : it.kind + it.state; }
  puff(x, y, z, smoke) { const m = new THREE.Mesh(this.puffGeo, (smoke ? this.smokeMat : this.steamMat).clone()); m.position.set(x, y, z); this.root.add(m); this.puffs.push({ m, t: 0, life: smoke ? 1.6 : 1.0, o: smoke ? 0.6 : 0.5 }); }

  update(dt, ctl = {}) {
    const k = this.k, ch = k.chef;
    // counter contents
    for (const [key, s] of k.slots) {
      const [i, j] = key.split(',').map(Number), it = s.plate ? { plate: s.plate } : s.item, sig = this.sig(it);
      let e = this.slotMeshes.get(key);
      if (!e || e.sig !== sig) {
        if (e && e.m) this.root.remove(e.m);
        const m = it ? this.itemMesh(it) : null;
        const top = k.at(i, j) === 'S' ? 1.28 : k.at(i, j) === 'C' ? 1.23 : 1.17;
        if (m) { m.position.set(this.wx(i), top, this.wz(j)); this.root.add(m); }
        e = { sig, m }; this.slotMeshes.set(key, e);
      }
      // progress: chopping on boards, cooking (then burning) on stoves
      const c = k.at(i, j); let frac = 0, col = '#5fd36a';
      if (c === 'C' && s.item && s.item.state === 'raw' && s.progress > 0) frac = s.progress / 1.4;
      if (c === 'S' && s.item && s.item.kind === 'meat') {
        if (s.item.state === 'raw') { frac = s.progress / 4.5; col = '#ffd23a'; if (Math.random() < dt * 4) this.puff(this.wx(i), 1.4, this.wz(j), false); }
        else if (s.item.state === 'cooked') { frac = (s.progress - 4.5) / 9; col = frac > 0.5 ? '#ff4a3a' : '#ff9a3a'; if (Math.random() < dt * (frac > 0.5 ? 8 : 2)) this.puff(this.wx(i), 1.4, this.wz(j), frac > 0.5); }
        else { frac = 1; col = '#3a2a24'; if (Math.random() < dt * 10) this.puff(this.wx(i), 1.4, this.wz(j), true); }
      }
      let b = this.bars.get(key);
      if (frac > 0) {
        if (!b) { b = barSprite(); this.bars.set(key, b); this.root.add(b.sp); }
        const sg = col + Math.round(frac * 40); if (sg !== b.last) { const g = b.cv.getContext('2d'); g.clearRect(0, 0, 96, 16); g.fillStyle = 'rgba(0,0,0,0.6)'; g.fillRect(0, 0, 96, 16); g.fillStyle = col; g.fillRect(2, 2, 92 * Math.min(1, frac), 12); b.tex.needsUpdate = true; b.last = sg; }
        b.sp.position.set(this.wx(i), 2.0, this.wz(j)); b.sp.visible = true;
      } else if (b) b.sp.visible = false;
    }
    // chef: position, facing, animation, held item
    this.chef.position.set(this.wx(ch.x), 0, this.wz(ch.z));
    const yaw = Math.atan2(ch.fx, ch.fz); let dy = yaw - this.chef.rotation.y; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); this.chef.rotation.y += dy * Math.min(1, dt * 14);
    const want = ctl.work ? 'interact-right' : ch.moving ? 'walk' : ch.hold ? 'holding-both' : 'idle';
    if (want !== this.animName) { this.anim.play(want); this.animName = want; }
    this.anim.update(dt * (want === 'walk' ? 1.4 : 1));
    const hs = this.sig(ch.hold);
    if (hs !== this.heldSig) { if (this.held) this.root.remove(this.held); this.held = ch.hold ? this.itemMesh(ch.hold) : null; if (this.held) this.root.add(this.held); this.heldSig = hs; }
    if (this.held) this.held.position.set(this.wx(ch.x + ch.fx * 0.38), 1.05, this.wz(ch.z + ch.fz * 0.38));
    const f = k.facing(); this.hl.visible = !!f; if (f) this.hl.position.set(this.wx(f.i), k.at(f.i, f.j) === 'X' ? 1.15 : 1.2, this.wz(f.j));
    this.hl.material.opacity = 0.25 + Math.sin(performance.now() * 0.008) * 0.1;
    for (const p of this.puffs) { p.t += dt; p.m.position.y += dt * 0.9; p.m.scale.setScalar(1 + p.t * 2); p.m.material.opacity = p.o * (1 - p.t / p.life); }
    this.puffs = this.puffs.filter((p) => { if (p.t < p.life) return true; this.root.remove(p.m); p.m.material.dispose(); return false; });
  }
  dispose() { this.game.scene.remove(this.root); }
}
