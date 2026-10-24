// The synthwave stage for the rhythm logic (rhythm/Rhythm.js): a gradient dusk sky with stars, a striped setting sun,
// wireframe mountain ranges, a glowing grid floor that rolls toward you and flares on the kick, a glassy four-lane
// highway with neon rails and pylons that light in sequence, the receptor pads that dip and flash when struck, note
// gems and hold beams in the lane colours, and burst rings and sparks for every hit.
import * as THREE from 'three';
import { LANES } from '../rhythm/Rhythm.js';

export const LANE_W = 1.1;
export const laneX = (l) => (l - (LANES - 1) / 2) * LANE_W;

export class Neon {
  constructor(game, { colors = ['#ff3ac8', '#3ae0ff', '#ffe03a', '#7aff5a'], sky = ['#0a0420', '#3a0a5a', '#ff3a8a'], sun = ['#ffe23a', '#ff3a8a'] } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0; this.pulse = 0; this.colors = colors.map((c) => new THREE.Color(c));
    // sky: a big dome with a vertical gradient and stars
    const skyM = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { top: { value: new THREE.Color(sky[0]) }, mid: { value: new THREE.Color(sky[1]) }, bot: { value: new THREE.Color(sky[2]) } },
      vertexShader: 'varying vec3 vp; void main(){ vp = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform vec3 top; uniform vec3 mid; uniform vec3 bot; varying vec3 vp; void main(){ float h = vp.y; vec3 c = h > 0.08 ? mix(mid, top, smoothstep(0.08, 0.6, h)) : mix(bot, mid, smoothstep(-0.02, 0.08, h)); gl_FragColor = vec4(c, 1.0); }' });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 16), skyM); dome.name = 'neon_sky'; this.root.add(dome);
    const sp = new Float32Array(900 * 3); for (let i = 0; i < 900; i++) { const a = Math.random() * Math.PI * 2, h = 0.12 + Math.random() * 0.85, r = 380; sp[i * 3] = Math.cos(a) * r * Math.sqrt(1 - h * h); sp[i * 3 + 1] = h * r; sp[i * 3 + 2] = Math.sin(a) * r * Math.sqrt(1 - h * h); }
    this.stars = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(sp, 3)), new THREE.PointsMaterial({ color: 0xffffff, size: 1.6, sizeAttenuation: false, transparent: true, opacity: 0.8 })); this.root.add(this.stars);
    // the sun: a disc with a vertical gradient and horizontal cut stripes that slide down
    this.sunM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { a: { value: new THREE.Color(sun[0]) }, b: { value: new THREE.Color(sun[1]) }, t: { value: 0 }, pulse: { value: 0 } },
      vertexShader: 'varying vec2 vu; void main(){ vu = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform vec3 a; uniform vec3 b; uniform float t; uniform float pulse; varying vec2 vu; void main(){ vec2 p = vu * 2.0 - 1.0; float r = length(p); if (r > 1.0) { float g = smoothstep(1.35, 1.0, r) * 0.35; gl_FragColor = vec4(b, g); return; } float y = vu.y; float band = fract(y * 9.0 + t * 0.4); float cut = y < 0.55 ? step(band, 0.22 + (0.55 - y) * 1.1) : 0.0; if (cut > 0.5) discard; vec3 c = mix(b, a, smoothstep(0.1, 0.95, y)) * (1.0 + pulse * 0.35); gl_FragColor = vec4(c, 1.0); }' });
    const sunMesh = new THREE.Mesh(new THREE.PlaneGeometry(130, 130), this.sunM); sunMesh.position.set(0, 34, -330); this.root.add(sunMesh);
    // wireframe mountain ranges either side of the road
    const ridge = (side, color, z0, scale) => { const g = new THREE.PlaneGeometry(240, 60, 48, 12); const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), d = Math.abs(x) / 120; const h = Math.max(0, (Math.sin(x * 0.07 + side) * 0.5 + Math.sin(x * 0.19 + side * 3) * 0.3 + Math.random() * 0.25 + 0.4) * (y + 30) / 60) * scale * (0.4 + d); p.setZ(i, h); } g.computeVertexNormals(); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color, wireframe: true, transparent: true, opacity: 0.55 })); m.rotation.x = -Math.PI / 2; m.position.set(side * 150, -0.5, z0); const fill = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: 0x0a0418 })); fill.rotation.x = -Math.PI / 2; fill.position.copy(m.position); fill.position.y -= 0.15; this.root.add(fill, m); };
    ridge(-1, 0xff3ac8, -170, 26); ridge(1, 0x3ae0ff, -170, 26); ridge(-1, 0x8a3aff, -260, 40); ridge(1, 0xff3a8a, -260, 40);
    // the grid floor: lines drawn in a shader, rolling toward the camera, brightening on the beat
    this.gridM = new THREE.ShaderMaterial({ transparent: true, uniforms: { t: { value: 0 }, pulse: { value: 0 }, col: { value: new THREE.Color('#ff3ac8') }, col2: { value: new THREE.Color('#3ae0ff') } },
      vertexShader: 'varying vec3 wp; void main(){ vec4 w = modelMatrix * vec4(position,1.0); wp = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'uniform float t; uniform float pulse; uniform vec3 col; uniform vec3 col2; varying vec3 wp; void main(){ vec2 g = vec2(wp.x / 4.0, (wp.z + t) / 4.0); vec2 f = abs(fract(g) - 0.5); vec2 w = fwidth(g); float line = max(1.0 - smoothstep(0.0, w.x * 1.6, 0.5 - f.x), 1.0 - smoothstep(0.0, w.y * 1.6, 0.5 - f.y)); float fade = smoothstep(-300.0, -40.0, wp.z) * 0.85 + 0.15; vec3 c = mix(col2, col, smoothstep(-200.0, 0.0, wp.z)); gl_FragColor = vec4(c * (0.6 + pulse * 0.9), line * fade); }' });
    this.gridM.extensions = { derivatives: true };
    const grid = new THREE.Mesh(new THREE.PlaneGeometry(700, 400), this.gridM); grid.rotation.x = -Math.PI / 2; grid.position.set(0, -0.3, -180); this.root.add(grid);
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(700, 400), new THREE.MeshBasicMaterial({ color: 0x07020f })); ground.rotation.x = -Math.PI / 2; ground.position.set(0, -0.32, -180); this.root.add(ground);
    // the highway: a dark glassy strip, lane lines, neon rails
    const W = LANES * LANE_W, L = 140;
    const road = new THREE.Mesh(new THREE.PlaneGeometry(W + 0.4, L), new THREE.MeshStandardMaterial({ color: 0x0c0818, roughness: 0.15, metalness: 0.8 })); road.rotation.x = -Math.PI / 2; road.position.set(0, 0, -L / 2 + 6); road.name = 'highway'; this.root.add(road);
    const laneLine = new THREE.MeshBasicMaterial({ color: 0x5a3a8a, transparent: true, opacity: 0.7 });
    for (let i = 1; i < LANES; i++) { const l = new THREE.Mesh(new THREE.PlaneGeometry(0.03, L), laneLine); l.rotation.x = -Math.PI / 2; l.position.set(-W / 2 + i * LANE_W, 0.005, -L / 2 + 6); this.root.add(l); }
    this.rails = [];
    for (const s of [-1, 1]) { const r = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.08, L), new THREE.MeshBasicMaterial({ color: s < 0 ? 0xff3ac8 : 0x3ae0ff, toneMapped: false })); r.position.set(s * (W / 2 + 0.2), 0.05, -L / 2 + 6); this.root.add(r); this.rails.push(r); }
    // lane tint strips that glow while a lane is held
    this.laneGlow = []; for (let l = 0; l < LANES; l++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(LANE_W * 0.96, 26), new THREE.MeshBasicMaterial({ color: this.colors[l], transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); m.rotation.x = -Math.PI / 2; m.position.set(laneX(l), 0.01, -12); this.root.add(m); this.laneGlow.push(m); }
    // pylons in pairs down the road, lit in sequence on the beat
    this.pylons = []; const pyG = new THREE.BoxGeometry(0.12, 1.8, 0.12);
    for (let i = 0; i < 18; i++) for (const s of [-1, 1]) { const m = new THREE.Mesh(pyG, new THREE.MeshBasicMaterial({ color: s < 0 ? 0xff3ac8 : 0x3ae0ff, toneMapped: false, transparent: true, opacity: 0.35 })); m.position.set(s * (W / 2 + 1.0), 0.9, 2 - i * 8); this.root.add(m); this.pylons.push({ m, i }); }
    // receptor pads at the hit line
    this.pads = []; this.hitLine = new THREE.Mesh(new THREE.PlaneGeometry(W, 0.06), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.8, toneMapped: false })); this.hitLine.rotation.x = -Math.PI / 2; this.hitLine.position.set(0, 0.012, 0); this.root.add(this.hitLine);
    for (let l = 0; l < LANES; l++) {
      const g = new THREE.Group(); g.position.set(laneX(l), 0.05, 0); this.root.add(g);
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.38, 0.05, 8, 32), new THREE.MeshBasicMaterial({ color: this.colors[l], toneMapped: false })); ring.rotation.x = -Math.PI / 2; g.add(ring);
      const core = new THREE.Mesh(new THREE.CircleGeometry(0.33, 32), new THREE.MeshBasicMaterial({ color: this.colors[l], transparent: true, opacity: 0.15, toneMapped: false })); core.rotation.x = -Math.PI / 2; core.position.y = 0.002; g.add(core);
      this.pads.push({ g, ring, core, down: 0, flash: 0 });
    }
    // note gems and hold beams, pooled
    this.gemG = new THREE.OctahedronGeometry(0.3, 0); this.gemG.scale(1.2, 0.5, 0.8);
    this.gemPool = []; this.beamPool = [];
    // bursts
    this.bursts = []; this.ringG = new THREE.RingGeometry(0.3, 0.42, 32);
    const pc = 400, pp = new Float32Array(pc * 3), pcol = new Float32Array(pc * 3); this.sparks = { pos: pp, col: pcol, vel: new Float32Array(pc * 3), life: new Float32Array(pc), n: pc, k: 0 };
    this.sparkPts = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(pp, 3)).setAttribute('color', new THREE.BufferAttribute(pcol, 3)), new THREE.PointsMaterial({ size: 0.12, vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }));
    this.sparkPts.frustumCulled = false; this.root.add(this.sparkPts);
  }
  gem(i) { while (this.gemPool.length <= i) { const m = new THREE.Mesh(this.gemG, new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false })); const edge = new THREE.LineSegments(new THREE.EdgesGeometry(this.gemG), new THREE.LineBasicMaterial({ color: 0xffffff, toneMapped: false })); m.add(edge); this.root.add(m); this.gemPool.push(m); } return this.gemPool[i]; }
  beam(i) { while (this.beamPool.length <= i) { const m = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.06, 1), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.7, toneMapped: false, depthWrite: false, blending: THREE.AdditiveBlending })); this.root.add(m); this.beamPool.push(m); } return this.beamPool[i]; }
  /** Place the visible notes: list of { lane, z, zTail, state, hit } (z of the head, negative = ahead). */
  drawNotes(list) {
    let g = 0, b = 0;
    for (const n of list) {
      const c = this.colors[n.lane];
      if (n.zTail !== undefined) { const bm = this.beam(b++), z0 = Math.min(0, n.z), len = Math.max(0.01, z0 - n.zTail); bm.visible = true; bm.scale.z = len; bm.position.set(laneX(n.lane), 0.05, z0 - len / 2); bm.material.color.copy(c).multiplyScalar(n.held ? 1.4 : n.broken ? 0.3 : 0.85); }
      if (n.showHead) { const m = this.gem(g++); m.visible = true; m.position.set(laneX(n.lane), 0.18, n.z); m.rotation.y = this.t * 2 + n.lane; m.material.color.copy(c); const s = 1 + Math.max(0, 1 - Math.abs(n.z) / 3) * 0.15; m.scale.setScalar(s); }
    }
    for (let i = g; i < this.gemPool.length; i++) this.gemPool[i].visible = false;
    for (let i = b; i < this.beamPool.length; i++) this.beamPool[i].visible = false;
  }
  press(lane, down) { const p = this.pads[lane]; p.down = down ? 1 : 0; }
  burst(lane, kind) {
    const p = this.pads[lane]; p.flash = 1; const c = kind === 'perfect' ? new THREE.Color('#ffffff') : this.colors[lane];
    const ring = new THREE.Mesh(this.ringG, new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: 1, toneMapped: false, depthWrite: false, blending: THREE.AdditiveBlending })); ring.rotation.x = -Math.PI / 2; ring.position.set(laneX(lane), 0.08, 0); this.root.add(ring); this.bursts.push({ m: ring, t: 0 });
    const S = this.sparks, n = kind === 'perfect' ? 26 : kind === 'great' ? 16 : 8;
    for (let i = 0; i < n; i++) { const k = S.k = (S.k + 1) % S.n, a = Math.random() * Math.PI * 2, sp = 2 + Math.random() * 4; S.pos.set([laneX(lane), 0.2, 0], k * 3); S.vel.set([Math.cos(a) * sp * 0.6, 2 + Math.random() * 4, Math.sin(a) * sp * 0.4 - 1], k * 3); S.life[k] = 0.5 + Math.random() * 0.4; S.col.set([this.colors[lane].r, this.colors[lane].g, this.colors[lane].b], k * 3); }
  }
  beat(strength = 1) { this.pulse = Math.max(this.pulse, strength); this.beatN = (this.beatN || 0) + 1; }
  update(dt, { speed = 18, held = [] } = {}) {
    this.t += dt; this.pulse = Math.max(0, this.pulse - dt * 3.5);
    this.gridM.uniforms.t.value = (this.gridM.uniforms.t.value + dt * speed) % 4; this.gridM.uniforms.pulse.value = this.pulse; this.sunM.uniforms.t.value = this.t; this.sunM.uniforms.pulse.value = this.pulse;
    for (const r of this.rails) r.scale.y = 1 + this.pulse * 0.8;
    const lit = (this.beatN || 0) % 18; for (const p of this.pylons) p.m.material.opacity = 0.25 + (p.i === lit || p.i === (lit + 9) % 18 ? 0.75 : 0) + this.pulse * 0.15;
    this.pads.forEach((p, l) => { p.flash = Math.max(0, p.flash - dt * 4); p.g.position.y = 0.05 - p.down * 0.06; p.g.scale.setScalar(1 + p.flash * 0.18 - p.down * 0.06); p.core.material.opacity = 0.15 + p.down * 0.35 + p.flash * 0.5; this.laneGlow[l].material.opacity = (held[l] ? 0.16 : 0) + p.down * 0.06; });
    for (let i = this.bursts.length - 1; i >= 0; i--) { const b = this.bursts[i]; b.t += dt; b.m.scale.setScalar(1 + b.t * 5); b.m.material.opacity = Math.max(0, 1 - b.t * 3); if (b.t > 0.35) { this.root.remove(b.m); b.m.material.dispose(); this.bursts.splice(i, 1); } }
    const S = this.sparks; for (let k = 0; k < S.n; k++) { if (S.life[k] <= 0) { S.pos[k * 3 + 1] = -50; continue; } S.life[k] -= dt; S.vel[k * 3 + 1] -= 12 * dt; for (let a = 0; a < 3; a++) S.pos[k * 3 + a] += S.vel[k * 3 + a] * dt; }
    this.sparkPts.geometry.attributes.position.needsUpdate = true; this.sparkPts.geometry.attributes.color.needsUpdate = true;
  }
}
