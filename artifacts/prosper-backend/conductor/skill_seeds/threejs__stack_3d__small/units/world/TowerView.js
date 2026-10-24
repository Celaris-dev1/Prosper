// The tower drawn from a Stack (tower/Stack.js): slabs whose colour walks round the hue wheel as the tower grows, a
// pedestal under the base, the sliding slab, cut pieces that tumble away and fade, a ring that flashes on a perfect,
// and a two-tone backdrop that shifts with height. It never changes the Stack.
import * as THREE from 'three';

export const PALETTES = {
  sunset: { hue: 0.02, step: 0.018, sat: 0.62, light: 0.6, bgA: 0xffb38a, bgB: 0x5a3a8a },
  ocean:  { hue: 0.5, step: 0.012, sat: 0.55, light: 0.55, bgA: 0x9be7ff, bgB: 0x1a3a6a },
  candy:  { hue: 0.85, step: 0.025, sat: 0.6, light: 0.68, bgA: 0xffe0f0, bgB: 0x8a5ac8 },
  forest: { hue: 0.28, step: 0.01, sat: 0.45, light: 0.5, bgA: 0xe8f0c0, bgB: 0x2a4a3a },
  mono:   { hue: 0.6, step: 0.0, sat: 0.08, light: 0.62, bgA: 0xf0f0f0, bgB: 0x404850 },
};

export class TowerView {
  constructor(game, { palette = 'sunset' } = {}) {
    this.game = game; this.p = PALETTES[palette] || PALETTES.sunset; this.root = new THREE.Group(); game.scene.add(this.root);
    this.geo = new THREE.BoxGeometry(1, 1, 1); this.meshes = []; this.falling = []; this.rings = []; this.t = 0;
    // backdrop: a big sphere with a vertical two-tone gradient that drifts with the tower height
    this.bgU = { a: { value: new THREE.Color(this.p.bgA) }, b: { value: new THREE.Color(this.p.bgB) }, shift: { value: 0 } };
    const bg = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: this.bgU,
      vertexShader: 'varying float h; void main(){ h = normalize(position).y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform vec3 a; uniform vec3 b; uniform float shift; varying float h; void main(){ float k = clamp(h * 0.9 + 0.35 - shift, 0.0, 1.0); gl_FragColor = vec4(mix(a, b, k), 1.0); }' }));
    bg.renderOrder = -2; this.bg = bg; game.scene.add(bg);
    this.slabMat = new THREE.MeshStandardMaterial({ roughness: 0.45, metalness: 0.05 });
    this.moving = new THREE.Mesh(this.geo, this.slabMat.clone()); this.moving.castShadow = true; this.moving.userData.body = true; this.root.add(this.moving);
  }
  color(n) { const p = this.p; return new THREE.Color().setHSL(((p.hue + n * p.step) % 1 + 1) % 1, p.sat, p.light); }
  build(stack) {
    for (const m of this.meshes) this.root.remove(m); for (const f of this.falling) this.root.remove(f.m); for (const r of this.rings) this.root.remove(r.m);
    this.meshes = []; this.falling = []; this.rings = []; this.seenCuts = 0;
    // a pedestal under the base so the tower stands on something
    const b = stack.layers[0], ped = new THREE.Mesh(this.geo, new THREE.MeshStandardMaterial({ color: this.color(0).multiplyScalar(0.75), roughness: 0.6 }));
    ped.scale.set(b.w, 40, b.d); ped.position.set(b.x, -20 - stack.o.height / 2, b.z); ped.receiveShadow = true; this.root.add(ped); this.meshes.push(ped);
    this.added = 0; this.sync(stack);
  }
  slab(l, n, mat) { const m = new THREE.Mesh(this.geo, mat || this.slabMat.clone()); m.material.color.copy(this.color(n)); m.scale.set(l.w, this.h, l.d); m.position.set(l.x, l.y, l.z); m.castShadow = m.receiveShadow = true; return m; }
  sync(stack) {
    this.h = stack.o.height;
    while (this.added < stack.layers.length) { const n = this.added, m = this.slab(stack.layers[n], n); this.root.add(m); this.meshes.push(m); this.added++; }
    while (this.seenCuts < stack.cuts.length) { const c = stack.cuts[this.seenCuts++], m = this.slab(c, stack.layers.length); this.root.add(m); this.falling.push({ m, c, vy: 0, t: 0 }); }
  }
  perfect(l) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(1, 0.04, 1), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.9, depthWrite: false }));
    m.position.set(l.x, l.y + this.h / 2, l.z); m.scale.set(l.w + 0.1, 1, l.d + 0.1); this.root.add(m); this.rings.push({ m, t: 0, w: l.w, d: l.d });
  }
  update(dt, stack) {
    this.t += dt; this.sync(stack);
    const mv = stack.moving; this.moving.visible = !!mv;
    if (mv) { this.moving.scale.set(mv.w, this.h, mv.d); this.moving.position.set(mv.x, mv.y, mv.z); this.moving.material.color.copy(this.color(stack.layers.length)); }
    for (const f of this.falling) {
      f.t += dt; f.vy -= 28 * dt; f.m.position.y += f.vy * dt;
      if (f.c.axis === 'x') { f.m.rotation.z -= f.c.spin * dt * 2.2; f.m.position.x += f.c.spin * dt * 1.2; } else { f.m.rotation.x += f.c.spin * dt * 2.2; f.m.position.z += f.c.spin * dt * 1.2; }
      if (f.t > 1.2) { f.m.material.transparent = true; f.m.material.opacity = Math.max(0, 1 - (f.t - 1.2)); }
    }
    this.falling = this.falling.filter((f) => { if (f.t < 2.3) return true; this.root.remove(f.m); return false; });
    for (const r of this.rings) { r.t += dt; const s = 1 + r.t * 1.6; r.m.scale.set(r.w * s + 0.1, 1, r.d * s + 0.1); r.m.material.opacity = Math.max(0, 0.9 - r.t * 1.6); }
    this.rings = this.rings.filter((r) => { if (r.t < 0.6) return true; this.root.remove(r.m); return false; });
    this.bgU.shift.value = Math.min(0.5, stack.top().y * 0.004);
  }
}
