// The arena for the contest logic (hoops/Hoops.js): a hardwood half court painted with the key, the arc and the
// centre circle, a glass backboard with its shooter's square, the orange rim and a cord net that swishes, the padded
// stanchion, ball racks at the five spots (four orange balls and a striped money ball each), tiered stands with an
// instanced crowd that cheers, a scoreboard cube with the clock, and arena lights.
import * as THREE from 'three';
import { COURT, RACKS } from '../hoops/Hoops.js';

let sd = 13; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);
function tex(w, h, draw) { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }

export function ballTexture(money = false) {
  return tex(512, 256, (x, w, h) => {
    if (money) { const cols = ['#e8342a', '#f6f4ef', '#2a5ae8']; for (let i = 0; i < 8; i++) { x.fillStyle = cols[i % 3]; x.fillRect(i * w / 8, 0, w / 8 + 1, h); } }
    else { const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#d8641e'); g.addColorStop(0.5, '#ef7a28'); g.addColorStop(1, '#c85a1a'); x.fillStyle = g; x.fillRect(0, 0, w, h); for (let k = 0; k < 4000; k++) { x.fillStyle = `rgba(0,0,0,${rnd() * 0.12})`; x.fillRect(rnd() * w, rnd() * h, 1.5, 1.5); } }
    x.strokeStyle = '#1a1110'; x.lineWidth = 5;
    x.beginPath(); x.moveTo(0, h / 2); x.lineTo(w, h / 2); x.stroke();
    for (const u of [0.25, 0.75]) { x.beginPath(); x.moveTo(u * w, 0); x.lineTo(u * w, h); x.stroke(); }
    for (const u of [0, 0.5]) { x.beginPath(); for (let i = 0; i <= 40; i++) { const t = i / 40, px = (u + 0.25 + Math.sin(t * Math.PI) * 0.16) * w, py = t * h; i ? x.lineTo(px, py) : x.moveTo(px, py); } x.stroke(); }
  });
}
export function buildBall(money = false) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(COURT.ballR, 28, 18), new THREE.MeshStandardMaterial({ map: ballTexture(money), roughness: 0.65 }));
  m.castShadow = true; return m;
}

export class Arena {
  constructor(game, { wood = '#c8955a', paint = '#1f4fa8', team = '#e8342a', crowd = 1 } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0;
    const o = COURT, hz = o.hoopZ;
    // floor: planks with the half-court markings
    const S = 2048, scale = S / 30; // texture covers 30 m x 30 m centred under the hoop end
    const floorTex = tex(S, S, (x) => {
      const pw = 0.09 * scale; for (let i = 0; i < S / pw; i++) { const c = new THREE.Color(wood).offsetHSL(0, (rnd() - 0.5) * 0.05, (rnd() - 0.5) * 0.06); x.fillStyle = '#' + c.getHexString(); x.fillRect(i * pw, 0, pw, S); x.fillStyle = 'rgba(0,0,0,0.12)'; x.fillRect(i * pw, 0, 1, S); for (let j = 0; j < 6; j++) { x.fillStyle = 'rgba(0,0,0,0.15)'; x.fillRect(i * pw, rnd() * S, pw, 1); } }
      const X = (m) => S / 2 + m * scale, Z = (m) => S / 2 + (m - 6) * scale;   // texture centre is 6 m out from the baseline area
      x.lineWidth = 0.05 * scale; x.strokeStyle = '#f6f4ef';
      const base = o.boardZ - 0.4, hzc = hz;
      x.fillStyle = paint; x.globalAlpha = 0.85; x.fillRect(X(-2.45), Z(base), 4.9 * scale, (5.8) * scale); x.globalAlpha = 1;
      x.strokeRect(X(-2.45), Z(base), 4.9 * scale, 5.8 * scale);
      x.beginPath(); x.arc(X(0), Z(base + 5.8), 1.8 * scale, 0, Math.PI); x.stroke();
      x.beginPath(); x.arc(X(0), Z(base + 5.8), 1.8 * scale, Math.PI, Math.PI * 2); x.setLineDash([0.3 * scale, 0.25 * scale]); x.stroke(); x.setLineDash([]);
      // three-point line: corners straight, then the 6.75 m arc
      const a0 = Math.asin(6.6 / 6.75); x.beginPath(); x.moveTo(X(-6.6), Z(base)); x.lineTo(X(-6.6), Z(hzc + Math.cos(a0) * 6.75)); x.arc(X(0), Z(hzc), 6.75 * scale, Math.PI / 2 + a0, Math.PI / 2 - a0, true); x.lineTo(X(6.6), Z(base)); x.stroke();
      x.beginPath(); x.moveTo(X(-7.5), Z(base)); x.lineTo(X(7.5), Z(base)); x.stroke();
      x.beginPath(); x.moveTo(X(-7.5), Z(base + 14)); x.lineTo(X(7.5), Z(base + 14)); x.stroke();
      x.beginPath(); x.arc(X(0), Z(base + 14), 1.8 * scale, Math.PI, 0); x.stroke();
      x.beginPath(); x.arc(X(0), Z(hzc), 1.25 * scale, 0, Math.PI); x.stroke();
      x.font = `bold ${1.4 * scale}px sans-serif`; x.textAlign = 'center'; x.fillStyle = team; x.globalAlpha = 0.85; x.fillText('HOOP SHOT', X(0), Z(base + 12.4)); x.globalAlpha = 1;
      x.fillStyle = 'rgba(255,255,255,0.05)'; x.fillRect(0, 0, S, S);
    });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.MeshStandardMaterial({ map: floorTex, roughness: 0.32, metalness: 0.05 })); floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, 6 - 0); floor.receiveShadow = true; floor.name = 'court'; this.root.add(floor);
    floor.position.z = 6;
    const apron = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshStandardMaterial({ color: 0x1a1d24, roughness: 0.9 })); apron.rotation.x = -Math.PI / 2; apron.position.set(0, -0.01, 6); apron.receiveShadow = true; this.root.add(apron);
    // backboard, rim, net, stanchion
    const glass = new THREE.Mesh(new THREE.BoxGeometry(o.boardW, o.boardH, 0.03), new THREE.MeshPhysicalMaterial({ color: 0xddeeff, transparent: true, opacity: 0.25, roughness: 0.05, metalness: 0.1 })); glass.position.set(0, o.boardY + o.boardH * 0.2, o.boardZ - 0.015); this.root.add(glass);
    const edgeM = new THREE.MeshBasicMaterial({ color: 0xf6f4ef });
    const frame = (w, h, y, th = 0.05) => { for (const [px, py, ww, hh] of [[0, y + h / 2, w, th], [0, y - h / 2, w, th], [-w / 2, y, th, h], [w / 2, y, th, h]]) { const b = new THREE.Mesh(new THREE.BoxGeometry(ww, hh, 0.02), edgeM); b.position.set(px, py, o.boardZ + 0.005); this.root.add(b); } };
    frame(o.boardW, o.boardH, o.boardY + o.boardH * 0.2); frame(0.59, 0.45, o.rimH + 0.2, 0.05);
    const rimM = new THREE.MeshStandardMaterial({ color: 0xff5a14, metalness: 0.6, roughness: 0.35, emissive: 0x401000 });
    const rim = new THREE.Mesh(new THREE.TorusGeometry(o.rimR, 0.01, 10, 48), rimM); rim.rotation.x = Math.PI / 2; rim.position.set(0, o.rimH, hz); rim.castShadow = true; this.root.add(rim); this.rim = rim;
    const bracket = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.06, 0.15), rimM); bracket.position.set(0, o.rimH - 0.02, o.boardZ + 0.07); this.root.add(bracket);
    // net: 12 cords from the rim narrowing down, drawn as lines whose bottom ring swings
    this.netN = 12; this.netRings = 5; const pts = new Float32Array(this.netN * this.netRings * 2 * 3 * 2);
    this.netGeo = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(pts, 3));
    this.net = new THREE.LineSegments(this.netGeo, new THREE.LineBasicMaterial({ color: 0xf6f4ef, transparent: true, opacity: 0.9 })); this.net.frustumCulled = false; this.root.add(this.net); this.swish = 0;
    const padM = new THREE.MeshStandardMaterial({ color: paint, roughness: 0.6 });
    const post = new THREE.Mesh(new THREE.BoxGeometry(0.35, 3.4, 0.35), padM); post.position.set(0, 1.7, o.boardZ - 1.9); post.castShadow = true; this.root.add(post);
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.2, 1.9), new THREE.MeshStandardMaterial({ color: 0x2a2d34, metalness: 0.5 })); arm.position.set(0, o.boardY + 0.3, o.boardZ - 0.95); this.root.add(arm);
    const baseB = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.7, 2.2), padM); baseB.position.set(0, 0.35, o.boardZ - 2.4); baseB.castShadow = true; this.root.add(baseB);
    // ball racks at the five spots
    this.racks = [];
    const rackM = new THREE.MeshStandardMaterial({ color: 0x2a2d34, metalness: 0.6, roughness: 0.4 });
    for (const r of RACKS) {
      const g = new THREE.Group(), out = Math.atan2(r.x, r.z - hz); g.position.set(r.x + Math.sin(out) * 1.0 + Math.cos(out) * 0.9, 0, r.z + Math.cos(out) * 1.0 - Math.sin(out) * 0.9); g.rotation.y = out + Math.PI / 2;
      const frameM = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.05, 0.3), rackM); frameM.position.y = 0.75; g.add(frameM);
      for (const s of [-0.65, 0.65]) { const l = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.75, 0.3), rackM); l.position.set(s, 0.37, 0); g.add(l); }
      const balls = []; for (let i = 0; i < 5; i++) { const b = buildBall(i === 4); b.position.set(-0.52 + i * 0.26, 0.9, 0); g.add(b); balls.push(b); }
      this.root.add(g); this.racks.push({ g, balls });
    }
    // stands and crowd behind the baseline and both sidelines
    const standM = new THREE.MeshStandardMaterial({ color: 0x23262e, roughness: 0.9 }), seats = [];
    const tier = (cx, cz, w, rot, rows) => { for (let k = 0; k < rows; k++) { const st = new THREE.Mesh(new THREE.BoxGeometry(w, 0.45, 0.9), standM); const g = new THREE.Group(); g.position.set(cx, 0, cz); g.rotation.y = rot; st.position.set(0, 0.25 + k * 0.45, -k * 0.9); g.add(st); this.root.add(g); for (let i = 0; i < w / 0.55; i++) if (rnd() < 0.85 * crowd) seats.push({ g, x: -w / 2 + 0.3 + i * 0.55, y: 0.5 + k * 0.45, z: -k * 0.9 }); } };
    tier(0, o.boardZ - 6.5, 26, 0, 9); tier(-12, 6, 24, Math.PI / 2, 9); tier(12, 6, 24, -Math.PI / 2, 9);
    const fan = new THREE.BoxGeometry(0.36, 0.62, 0.28); fan.translate(0, 0.31, 0);
    this.crowd = new THREE.InstancedMesh(fan, new THREE.MeshStandardMaterial({ roughness: 0.8 }), seats.length); this.seats = seats;
    const c = new THREE.Color(), pal = [team, paint, '#f6f4ef', '#2a2a2a', '#f0c040', '#8a5a3a'];
    seats.forEach((s, i) => { c.set(pal[Math.floor(rnd() * pal.length)]).offsetHSL(0, 0, (rnd() - 0.5) * 0.15); this.crowd.setColorAt(i, c); s.ph = rnd() * 6; });
    this.root.add(this.crowd); this.cheer = 0; this._m = new THREE.Matrix4(); this._v = new THREE.Vector3(); this._q = new THREE.Quaternion();
    // scoreboard cube over centre court
    this.boardCv = document.createElement('canvas'); this.boardCv.width = 512; this.boardCv.height = 256; this.boardTex = new THREE.CanvasTexture(this.boardCv); this.boardTex.colorSpace = THREE.SRGBColorSpace;
    const cube = new THREE.Group(), face = new THREE.MeshBasicMaterial({ map: this.boardTex }), dark = new THREE.MeshStandardMaterial({ color: 0x15171c });
    const box = new THREE.Mesh(new THREE.BoxGeometry(4, 2, 4), [face, face, dark, dark, face, face]); cube.add(box); cube.position.set(0, 9, 8); this.root.add(cube); this.cube = cube;
    this.setBoard('0', '60.0');
    // lights: rows of fixtures over the court
    const lampM = new THREE.MeshBasicMaterial({ color: 0xfff4dd });
    for (let i = -2; i <= 2; i++) for (let j = 0; j < 3; j++) { const l = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.1, 0.6), lampM); l.position.set(i * 4, 12, -2 + j * 6); this.root.add(l); }
    const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshStandardMaterial({ color: 0x0c0d10 })); ceiling.rotation.x = Math.PI / 2; ceiling.position.set(0, 13, 6); this.root.add(ceiling);
    const back = new THREE.Mesh(new THREE.PlaneGeometry(60, 14), new THREE.MeshStandardMaterial({ color: 0x14161b })); back.position.set(0, 7, -16); this.root.add(back);
    const banner = new THREE.Mesh(new THREE.PlaneGeometry(10, 1.2), new THREE.MeshBasicMaterial({ map: tex(1024, 128, (x, w, h) => { x.fillStyle = team; x.fillRect(0, 0, w, h); x.fillStyle = '#fff'; x.font = 'bold 84px sans-serif'; x.textAlign = 'center'; x.fillText('THREE-POINT CONTEST', w / 2, 96); }) }));
    banner.position.set(0, 6.4, -15.9); this.root.add(banner);
  }
  setBoard(score, clock) {
    const x = this.boardCv.getContext('2d'), w = 512, h = 256; x.fillStyle = '#08090c'; x.fillRect(0, 0, w, h);
    x.fillStyle = '#ff5a14'; x.font = 'bold 110px monospace'; x.textAlign = 'center'; x.fillText(clock, w / 2, 120);
    x.fillStyle = '#ffd23a'; x.font = 'bold 80px monospace'; x.fillText(score, w / 2, 220); this.boardTex.needsUpdate = true;
  }
  /** Rack i's ball k visible or not. */
  showBall(i, k, on) { const r = this.racks[i]; if (r && r.balls[k]) r.balls[k].visible = on; }
  resetRacks() { for (const r of this.racks) for (const b of r.balls) b.visible = true; }
  update(dt, ball) {
    this.t += dt; this.swish = Math.max(0, this.swish - dt * 1.6); this.cheer = Math.max(0, this.cheer - dt * 0.7);
    // net: rings hang below the rim, narrowing, and kick out and back when the ball goes through
    const P = this.netGeo.attributes.position, o = COURT, n = this.netN, R = this.netRings; let k = 0;
    const ring = (j, i) => { const u = j / (R - 1), a = (i / n) * Math.PI * 2 + (j % 2 ? Math.PI / n : 0), r = o.rimR * (1 - 0.35 * u) * (1 + this.swish * 0.25 * Math.sin(u * 3)), y = o.rimH - u * 0.42 - this.swish * 0.06 * u + Math.sin(this.t * 2 + i) * 0.003; return [Math.cos(a) * r, y, o.hoopZ + Math.sin(a) * r]; };
    for (let j = 0; j < R - 1; j++) for (let i = 0; i < n; i++) { const a = ring(j, i), b = ring(j + 1, i), c = ring(j + 1, (i + n - 1) % n); P.setXYZ(k++, ...a); P.setXYZ(k++, ...b); P.setXYZ(k++, ...a); P.setXYZ(k++, ...c); }
    P.needsUpdate = true; this.netGeo.setDrawRange(0, k);
    // crowd bobs, jumps when cheering
    const m = this._m, v = this._v, q = this._q;
    this.seats.forEach((s, i) => { const j = this.cheer > 0 ? Math.max(0, Math.sin(this.t * 9 + s.ph)) * 0.25 * this.cheer : Math.sin(this.t * 1.5 + s.ph) * 0.02; v.set(s.x, s.y + j, s.z).applyMatrix4(s.g.matrixWorld); q.copy(s.g.quaternion); m.compose(v, q, new THREE.Vector3(1, 1, 1)); this.crowd.setMatrixAt(i, m); });
    this.crowd.instanceMatrix.needsUpdate = true;
    this.cube.rotation.y += dt * 0.1;
  }
}
