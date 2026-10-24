// The neon arcade for the air hockey logic (hockey/Hockey.js): a table built from the same rails the puck bounces
// off (rounded corners, goal slots), a glossy playfield printed with its air holes, centre line and circle and goal
// creases, neon strips in each player's colour, mallets and a glowing puck with a trail, sparks on every strike,
// an overhead LED scoreboard, and a synthwave room: a glowing grid floor, neon tubes on the walls and cabinets in
// the gloom. Goals flash the table and burst confetti.
import * as THREE from 'three';
import { T, rails } from '../hockey/Hockey.js';

let sd = 13; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0.2, ...o });
const neon = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, transparent: opacity < 1, opacity, toneMapped: false });
function tex(w, h, draw) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
const dotT = tex(64, 64, (x, w) => { const g = x.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.35, 'rgba(255,255,255,0.5)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w); });

export const H = 0.8;   // playfield height

function fieldTexture({ c1, c2, title }) {
  const k = 500, W = Math.round(2 * T.W * k), L = Math.round(2 * T.L * k), X = (x) => (x + T.W) * k, Z = (z) => (z + T.L) * k;
  return tex(W, L, (x) => {
    const g = x.createLinearGradient(0, 0, 0, L); g.addColorStop(0, '#120a24'); g.addColorStop(0.5, '#0a0a18'); g.addColorStop(1, '#0a1424'); x.fillStyle = g; x.fillRect(0, 0, W, L);
    // air holes
    x.fillStyle = 'rgba(0,0,0,0.75)'; for (let i = 0; i < W; i += 15) for (let j = 0; j < L; j += 15) { x.beginPath(); x.arc(i + 7, j + 7, 1.8, 0, 7); x.fill(); }
    x.fillStyle = 'rgba(255,255,255,0.05)'; for (let i = 0; i < W; i += 15) for (let j = 0; j < L; j += 15) { x.beginPath(); x.arc(i + 7.6, j + 7.6, 1.2, 0, 7); x.fill(); }
    const line = (col, w, fn) => { x.strokeStyle = col; x.lineWidth = w; x.shadowColor = col; x.shadowBlur = 18; x.beginPath(); fn(); x.stroke(); x.shadowBlur = 0; };
    line('#ffffff', 5, () => { x.moveTo(0, Z(0)); x.lineTo(W, Z(0)); });
    line('#ffffffcc', 4, () => x.arc(X(0), Z(0), 0.16 * k, 0, 7));
    line(c2, 6, () => x.arc(X(0), Z(-T.L), 0.26 * k, 0, Math.PI)); line(c1, 6, () => x.arc(X(0), Z(T.L), 0.26 * k, Math.PI, Math.PI * 2));
    line(c2, 3, () => { x.moveTo(0, Z(-T.L * 0.5)); x.lineTo(W, Z(-T.L * 0.5)); }); line(c1, 3, () => { x.moveTo(0, Z(T.L * 0.5)); x.lineTo(W, Z(T.L * 0.5)); });
    x.save(); x.translate(X(0), Z(0)); x.rotate(-Math.PI / 2); x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = 'italic 900 64px "Arial Black", Impact, sans-serif';
    x.globalAlpha = 0.25; x.fillStyle = '#ffffff'; x.fillText(title, 0, -0.32 * k * 1.15); x.fillText(title, 0, 0.32 * k * 1.15); x.restore(); x.globalAlpha = 1;
  });
}

export function buildMallet(color) {
  const g = new THREE.Group(), body = std(0x1a1a22, { roughness: 0.3, metalness: 0.5 }), R = T.mallet;
  const base = new THREE.Mesh(new THREE.CylinderGeometry(R, R, 0.018, 32), body); base.position.y = 0.009; g.add(base);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(R * 0.98, 0.005, 8, 40), neon(color)); ring.rotation.x = Math.PI / 2; ring.position.y = 0.012; g.add(ring);
  const dome = new THREE.Mesh(new THREE.SphereGeometry(R * 0.8, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), std(color, { emissive: color, emissiveIntensity: 0.35, roughness: 0.25 })); dome.scale.y = 0.45; dome.position.y = 0.018; g.add(dome);
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.022, 0.05, 16), body); neck.position.y = 0.06; g.add(neck);
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.03, 16, 12), std(color, { emissive: color, emissiveIntensity: 0.25, roughness: 0.3 })); knob.position.y = 0.095; g.add(knob);
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: dotT, color, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0.6 })); glow.scale.setScalar(0.3); glow.position.y = 0.004; g.add(glow);
  g.traverse((m) => { if (m.isMesh) m.castShadow = true; });
  return g;
}

export class Arena {
  constructor(game, { c1 = '#2ae8ff', c2 = '#ff2a9a', puck = '#f4ff4a', title = 'NEON PUCK', names = ['YOU', 'CPU'] } = {}) {
    this.game = game; const sc = game.scene; this.root = new THREE.Group(); sc.add(this.root); this.t = 0; this.c1 = c1; this.c2 = c2; this.names = names; this.title = title; this.flashT = 0; this.flashCol = new THREE.Color(c1);
    // table: body, legs, playfield, rails with neon tops, goal slots
    const body = std(0x15141e, { roughness: 0.35, metalness: 0.4 }), W = T.W, L = T.L;
    const box = new THREE.Mesh(new THREE.BoxGeometry(2 * W + 0.16, 0.22, 2 * L + 0.22), body); box.position.y = H - 0.13; box.castShadow = box.receiveShadow = true; this.root.add(box);
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const leg = new THREE.Mesh(new THREE.BoxGeometry(0.1, H - 0.22, 0.1), body); leg.position.set(sx * (W - 0.05), (H - 0.22) / 2, sz * (L - 0.1)); this.root.add(leg); }
    const apron = new THREE.Mesh(new THREE.BoxGeometry(2 * W + 0.1, 0.4, 2 * L - 0.1), std(0x0e0d16)); apron.position.y = 0.45; this.root.add(apron);
    this.strips = [];
    for (const [sz, col] of [[1, c1], [-1, c2]]) for (const sx of [-1, 1]) { const s = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.012, L), neon(col)); s.position.set(sx * (W + 0.081), H - 0.06, sz * L / 2); this.root.add(s); this.strips.push(s); const u = new THREE.Mesh(new THREE.BoxGeometry(0.01, 0.01, L), neon(col, 0.6)); u.position.set(sx * (W + 0.02), 0.2, sz * L / 2); this.root.add(u); }
    for (const [sz, col] of [[1, c1], [-1, c2]]) { const s = new THREE.Mesh(new THREE.BoxGeometry(2 * W + 0.16, 0.012, 0.012), neon(col)); s.position.set(0, H - 0.06, sz * (L + 0.111)); this.root.add(s); this.strips.push(s); }
    const field = new THREE.Mesh(new THREE.PlaneGeometry(2 * W, 2 * L), new THREE.MeshPhysicalMaterial({ map: fieldTexture({ c1, c2, title }), roughness: 0.35, metalness: 0.0, clearcoat: 0.6, clearcoatRoughness: 0.15 })); field.rotation.x = -Math.PI / 2; field.position.y = H; field.receiveShadow = true; this.root.add(field);
    const railM = std(0x22202e, { roughness: 0.3, metalness: 0.6 });
    for (const [a, b] of rails()) {
      const dx = b[0] - a[0], dz = b[1] - a[1], len = Math.hypot(dx, dz), nx = -dz / len, nz = dx / len, out = (a[0] + b[0]) / 2 * nx + (a[1] + b[1]) / 2 * nz > 0 ? 1 : -1;
      const m = new THREE.Mesh(new THREE.BoxGeometry(len + 0.004, 0.035, 0.03), railM); m.position.set((a[0] + b[0]) / 2 + nx * out * 0.015, H + 0.0175, (a[1] + b[1]) / 2 + nz * out * 0.015); m.rotation.y = -Math.atan2(dz, dx); m.castShadow = true; this.root.add(m);
      const zc = (a[1] + b[1]) / 2, top = new THREE.Mesh(new THREE.BoxGeometry(len + 0.004, 0.004, 0.008), neon(zc > 0.01 ? c1 : zc < -0.01 ? c2 : '#ffffff')); top.position.set(m.position.x, H + 0.037, m.position.z); top.rotation.y = m.rotation.y; this.root.add(top); this.strips.push(top);
    }
    for (const [sz, col] of [[1, c1], [-1, c2]]) { const slot = new THREE.Mesh(new THREE.BoxGeometry(2 * T.goal, 0.03, 0.06), neon('#000000')); slot.position.set(0, H - 0.01, sz * (L + 0.03)); this.root.add(slot); const fr = new THREE.Mesh(new THREE.BoxGeometry(2 * T.goal + 0.02, 0.006, 0.006), neon(col)); fr.position.set(0, H + 0.003, sz * (L + 0.003)); this.root.add(fr); }
    // mallets and puck
    this.mallets = [buildMallet(c1), buildMallet(c2)]; this.mallets.forEach((m) => this.root.add(m)); this.mallets[0].userData.body = true;
    const pm = new THREE.Group(); const disc = new THREE.Mesh(new THREE.CylinderGeometry(T.puck, T.puck, 0.01, 32), std(0x111118, { roughness: 0.25, metalness: 0.5 })); disc.position.y = 0.005; pm.add(disc);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(T.puck * 0.97, 0.004, 8, 40), neon(puck)); rim.rotation.x = Math.PI / 2; rim.position.y = 0.008; pm.add(rim); this.puckRim = rim;
    const pg = new THREE.Sprite(new THREE.SpriteMaterial({ map: dotT, color: puck, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0.8 })); pg.scale.setScalar(0.2); pg.position.y = 0.006; pm.add(pg); this.puckGlow = pg;
    this.puck = pm; this.root.add(pm);
    this.trailN = 24; this.trail = []; const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.trailN * 3), 3)); tg.setAttribute('color', new THREE.BufferAttribute(new Float32Array(this.trailN * 3), 3));
    this.trailL = new THREE.Line(tg, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false })); this.trailL.frustumCulled = false; this.root.add(this.trailL); this.trailCol = new THREE.Color(puck);
    // sparks and confetti
    this.pN = 500; this.parts = []; this.pPos = new Float32Array(this.pN * 3); this.pCol = new Float32Array(this.pN * 3);
    for (let i = 0; i < this.pN; i++) this.parts.push({ life: 0, max: 1, x: 0, y: -9, z: 0, vx: 0, vy: 0, vz: 0, c: new THREE.Color(), g: 0 });
    const ppg = new THREE.BufferGeometry(); ppg.setAttribute('position', new THREE.BufferAttribute(this.pPos, 3)); ppg.setAttribute('color', new THREE.BufferAttribute(this.pCol, 3));
    this.points = new THREE.Points(ppg, new THREE.PointsMaterial({ size: 0.025, map: dotT, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); this.points.frustumCulled = false; this.root.add(this.points); this.pi = 0;
    // overhead scoreboard
    this.boardCv = document.createElement('canvas'); this.boardCv.width = 1024; this.boardCv.height = 320; this.boardT = new THREE.CanvasTexture(this.boardCv); this.boardT.colorSpace = THREE.SRGBColorSpace;
    const bb = new THREE.Group(); bb.position.set(0, 1.55, -1.75); this.root.add(bb);
    const frame = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.5, 0.12), body); bb.add(frame);
    for (const s of [-1, 1]) { const face = new THREE.Mesh(new THREE.PlaneGeometry(1.42, 0.44), new THREE.MeshBasicMaterial({ map: this.boardT, toneMapped: false })); face.position.z = s * 0.061; face.rotation.y = s > 0 ? 0 : Math.PI; bb.add(face); }
    for (const s of [-1, 1]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 1.55, 8), std(0x2a2836, { metalness: 0.6 })); c.position.set(s * 0.68, -0.78, 0); bb.add(c); }
    this.board = bb; this.setScore([0, 0]);
    const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.03, 2.0), neon('#ffffff', 0.5)); lamp.position.set(0, 2.3, 0); this.root.add(lamp);
    const top = new THREE.SpotLight(0xffffff, 5, 6, 0.9, 0.6, 1.5); top.position.set(0, 2.0, 0); top.target.position.set(0, H, 0); top.castShadow = true; top.shadow.mapSize.set(1024, 1024); this.root.add(top, top.target);
    const fill1 = new THREE.PointLight(c1, 1.2, 6, 1.6); fill1.position.set(0, 1.4, 2.0); this.root.add(fill1); const fill2 = new THREE.PointLight(c2, 1.2, 6, 1.6); fill2.position.set(0, 1.4, -2.0); this.root.add(fill2);
    this.room(c1, c2);
  }
  room(c1, c2) {
    const sc = this.root;
    const floorM = new THREE.ShaderMaterial({ uniforms: { t: { value: 0 }, c1: { value: new THREE.Color(c2) }, c2: { value: new THREE.Color(c1) } },
      vertexShader: 'varying vec2 vu; varying vec3 vw; void main(){ vu = uv; vec4 w = modelMatrix * vec4(position, 1.0); vw = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'uniform float t; uniform vec3 c1; uniform vec3 c2; varying vec2 vu; varying vec3 vw; void main(){ vec2 g = abs(fract(vw.xz * 1.0) - 0.5); float l = smoothstep(0.47, 0.5, max(g.x, g.y)); float d = length(vw.xz); vec3 col = mix(c1, c2, 0.5 + 0.5 * sin(d * 0.6 - t * 0.6)); vec3 base = vec3(0.02, 0.01, 0.04); gl_FragColor = vec4(base + col * l * 0.55 * (smoothstep(1.2, 3.0, d)) * (1.0 - smoothstep(4.0, 12.0, d)) , 1.0); }' });
    this.floorM = floorM; const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), floorM); floor.rotation.x = -Math.PI / 2; sc.add(floor);
    const shadowCatcher = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.ShadowMaterial({ opacity: 0.5 })); shadowCatcher.rotation.x = -Math.PI / 2; shadowCatcher.position.y = 0.002; shadowCatcher.receiveShadow = true; sc.add(shadowCatcher);
    const wallM = std(0x0c0a16, { roughness: 0.9 });
    for (const [x, z, ry] of [[0, -7, 0], [-7, 0, Math.PI / 2], [7, 0, -Math.PI / 2], [0, 7, Math.PI]]) { const w = new THREE.Mesh(new THREE.PlaneGeometry(14, 5), wallM); w.position.set(x, 2.5, z); w.rotation.y = ry; sc.add(w); for (const [y, c] of [[2.9, c2], [3.1, c1]]) { const tube = new THREE.Mesh(new THREE.BoxGeometry(12, 0.03, 0.03), neon(c)); tube.position.set(x * 0.99, y, z * 0.99); tube.rotation.y = ry; sc.add(tube); } }
    // a neon sign and some cabinets in the gloom
    const signT = tex(1024, 256, (x, w, h) => { x.clearRect(0, 0, w, h); x.font = 'italic 900 150px "Arial Black", Impact, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.shadowColor = c2; x.shadowBlur = 30; x.strokeStyle = c2; x.lineWidth = 8; x.strokeText(this.title, w / 2, h / 2); x.fillStyle = '#ffe0f4'; x.fillText(this.title, w / 2, h / 2); });
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(4, 1), new THREE.MeshBasicMaterial({ map: signT, transparent: true, toneMapped: false })); sign.position.set(0, 3.0, -6.95); sc.add(sign);
    for (let i = 0; i < 8; i++) { const side = i < 4 ? -1 : 1, z = -4.5 + (i % 4) * 2.6; const cab = new THREE.Group(); cab.position.set(side * 6.2, 0, z); cab.rotation.y = side * -Math.PI / 2; sc.add(cab); const b = new THREE.Mesh(new THREE.BoxGeometry(0.8, 1.8, 0.8), std(0x14121e)); b.position.y = 0.9; cab.add(b); const scr = new THREE.Mesh(new THREE.PlaneGeometry(0.6, 0.45), neon(new THREE.Color().setHSL(rnd(), 0.8, 0.45), 0.85)); scr.position.set(0, 1.35, 0.41); cab.add(scr); const mq = new THREE.Mesh(new THREE.PlaneGeometry(0.7, 0.16), neon(i % 2 ? c1 : c2)); mq.position.set(0, 1.72, 0.41); cab.add(mq); }
  }
  setScore(s) {
    const x = this.boardCv.getContext('2d'), W = 1024, Hh = 320; x.fillStyle = '#05040a'; x.fillRect(0, 0, W, Hh);
    const dig = (n, cx, col) => { x.font = 'bold 200px monospace'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = col + '22'; x.fillText('8', cx, 175); x.shadowColor = col; x.shadowBlur = 25; x.fillStyle = col; x.fillText(String(n), cx, 175); x.shadowBlur = 0; };
    dig(s[0], 250, this.c1); dig(s[1], 774, this.c2); x.fillStyle = '#ffffff'; x.font = 'bold 40px monospace'; x.textAlign = 'center'; x.fillText(this.names[0], 250, 40); x.fillText(this.names[1], 774, 40); x.font = 'bold 120px monospace'; x.fillText(':', 512, 170); this.boardT.needsUpdate = true;
  }
  spark(x, z, n, color, speed = 1.2) { const c = new THREE.Color(color); for (let i = 0; i < n; i++) { const p = this.parts[this.pi = (this.pi + 1) % this.pN]; const a = rnd() * Math.PI * 2, s = speed * (0.3 + rnd()); p.x = x; p.y = H + 0.015; p.z = z; p.vx = Math.cos(a) * s; p.vz = Math.sin(a) * s; p.vy = rnd() * speed * 0.8; p.life = p.max = 0.25 + rnd() * 0.3; p.c.copy(c); p.g = 4; } }
  confetti(side) { const z = side === 0 ? -T.L : T.L; for (let i = 0; i < 160; i++) { const p = this.parts[this.pi = (this.pi + 1) % this.pN]; p.x = (rnd() - 0.5) * 0.6; p.y = H + 0.05; p.z = z; const a = rnd() * Math.PI * 2; p.vx = Math.cos(a) * 1.2; p.vz = Math.sin(a) * 1.2 + (side === 0 ? 0.8 : -0.8); p.vy = 1.5 + rnd() * 2; p.life = p.max = 1.2 + rnd() * 0.8; p.c.setHSL(rnd(), 0.9, 0.6); p.g = 4.5; } }
  flash(color) { this.flashT = 1; this.flashCol.set(color); }
  update(dt, tb, lastHit) {
    this.t += dt; this.floorM.uniforms.t.value = this.t; this.flashT = Math.max(0, this.flashT - dt * 1.2);
    tb.m.forEach((m, i) => { this.mallets[i].position.set(m.x, H, m.z); });
    const p = tb.puck; this.puck.position.set(p.x, H, p.z); this.puck.rotation.y += Math.hypot(p.vx, p.vz) * dt * 3; this.puck.visible = Math.abs(p.z) < T.L + 0.08;
    const sp = Math.hypot(p.vx, p.vz); this.puckGlow.scale.setScalar(0.18 + Math.min(0.25, sp * 0.02));
    // trail coloured by whoever hit it last
    const col = lastHit === 0 ? new THREE.Color(this.c1) : lastHit === 1 ? new THREE.Color(this.c2) : this.trailCol; const last = this.trail[this.trail.length - 1]; if (last && Math.hypot(last[0] - p.x, last[2] - p.z) > 0.25) this.trail.length = 0; this.trail.push([p.x, H + 0.008, p.z]); while (this.trail.length > this.trailN) this.trail.shift();
    const tp = this.trailL.geometry.attributes.position, tc = this.trailL.geometry.attributes.color, n = this.trail.length, fade = Math.min(1, sp / 3);
    for (let i = 0; i < this.trailN; i++) { const q = this.trail[Math.max(0, i - (this.trailN - n))] || [p.x, H, p.z]; tp.setXYZ(i, q[0], q[1], q[2]); const a = Math.max(0, (i - (this.trailN - n)) / this.trailN) * fade; tc.setXYZ(i, col.r * a, col.g * a, col.b * a); }
    tp.needsUpdate = true; tc.needsUpdate = true;
    // goal flash on the neon strips
    const k = this.flashT > 0 ? (Math.sin(this.t * 30) > 0 ? 1 : 0.2) : 1; for (const s of this.strips) { if (!s.userData.c) s.userData.c = s.material.color.clone(); s.material.color.copy(this.flashT > 0 ? this.flashCol : s.userData.c).multiplyScalar(k); }
    for (let i = 0; i < this.pN; i++) { const q = this.parts[i]; if (q.life > 0) { q.life -= dt; q.vy -= q.g * dt; q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt; if (q.y < H && Math.abs(q.x) < T.W && Math.abs(q.z) < T.L) { q.y = H; q.vy *= -0.3; q.vx *= 0.7; q.vz *= 0.7; } } const a = Math.max(0, q.life / q.max); this.pPos[i * 3] = q.x; this.pPos[i * 3 + 1] = q.life > 0 ? q.y : -9; this.pPos[i * 3 + 2] = q.z; this.pCol[i * 3] = q.c.r * a; this.pCol[i * 3 + 1] = q.c.g * a; this.pCol[i * 3 + 2] = q.c.b * a; }
    this.points.geometry.attributes.position.needsUpdate = true; this.points.geometry.attributes.color.needsUpdate = true;
  }
}
