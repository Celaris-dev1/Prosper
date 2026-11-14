import { castInto } from '../runtime/Cast.js';
// The archipelago drawn from the flight logic (flight/Flight.js): a vertex-coloured terrain mesh sampled from the
// same height function (reef, sand, grass, rock, snow), see-through tropical water over the shallows, instanced palm
// and pine trees, drifting cloud banks, a procedural stunt plane with a spinning prop, nav lights and a smoke trail,
// glowing rings (the next one gold, boost rings cyan) and a guide arrow toward the next ring.
import * as THREE from 'three';
import { height, ISLANDS, forward } from '../flight/Flight.js';

const SIZE = 1700, SEG = 220;
let sd = 5; const rnd = () => ((sd = (sd * 16807) % 2147483647) / 2147483647);

function terrainColor(h, slope, c) {
  if (h < -6) return c.set(0x1d6f8a);
  if (h < -1.5) return c.set(0x3fc2b5).lerp(new THREE.Color(0x1d6f8a), (-1.5 - h) / 4.5);
  if (h < 2.5) return c.set(0xf0dca0);
  if (slope > 0.75 || h > 95) return h > 120 ? c.set(0xf4f6fa) : c.set(0x8a8478).lerp(new THREE.Color(0x6f6a62), Math.min(1, slope - 0.75));
  return c.set(0x5dab3c).lerp(new THREE.Color(0x2f7a32), Math.min(1, h / 70));
}

export function buildPlane(color = '#ff4a3a') {
  const g = new THREE.Group(), body = new THREE.MeshStandardMaterial({ color, roughness: 0.4, metalness: 0.2 }), white = new THREE.MeshStandardMaterial({ color: 0xf4f4f0, roughness: 0.45 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x22252c, roughness: 0.5, metalness: 0.4 });
  const fus = new THREE.Mesh(new THREE.CapsuleGeometry(0.55, 4.2, 6, 14), body); fus.rotation.x = Math.PI / 2; g.add(fus);
  const nose = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.58, 0.6, 14), dark); nose.rotation.x = Math.PI / 2; nose.position.z = 2.55; g.add(nose);
  const wing = new THREE.Mesh(new THREE.BoxGeometry(8.4, 0.14, 1.5), white); wing.position.set(0, -0.15, 0.55); g.add(wing);
  for (const s of [-1, 1]) { const tip = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.16, 1.5), body); tip.position.set(s * 3.9, -0.15, 0.55); g.add(tip); }
  const stab = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.1, 0.9), white); stab.position.set(0, 0.05, -2.45); g.add(stab);
  const fin = new THREE.Mesh(new THREE.BoxGeometry(0.12, 1.3, 1.1), body); fin.position.set(0, 0.7, -2.45); g.add(fin);
  const glass = new THREE.Mesh(new THREE.SphereGeometry(0.5, 14, 10, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshPhysicalMaterial({ color: 0x88c8ff, roughness: 0.05, metalness: 0.1, transmission: 0.3, transparent: true, opacity: 0.75 }));
  glass.scale.set(0.9, 0.8, 1.6); glass.position.set(0, 0.42, 0.3); g.add(glass);
  for (const s of [-1, 1]) { const strut = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.8), dark); strut.position.set(s * 0.8, -0.75, 1.2); g.add(strut); const wheel = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.16, 12), dark); wheel.rotation.z = Math.PI / 2; wheel.position.set(s * 0.8, -1.15, 1.2); g.add(wheel); }
  const prop = new THREE.Group(); prop.position.z = 2.9; for (const a of [0, Math.PI]) { const b = new THREE.Mesh(new THREE.BoxGeometry(0.16, 1.6, 0.06), dark); b.position.y = 0.8 * Math.cos(a); b.rotation.z = 0; const piv = new THREE.Group(); piv.rotation.z = a; b.position.set(0, 0.8, 0); piv.add(b); prop.add(piv); }
  const disc = new THREE.Mesh(new THREE.CircleGeometry(1.7, 24), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.08, depthWrite: false, side: THREE.DoubleSide })); prop.add(disc); g.add(prop);
  const navL = new THREE.Mesh(new THREE.SphereGeometry(0.12, 8, 6), new THREE.MeshBasicMaterial({ color: 0xff2020 })), navR = navL.clone(); navR.material = new THREE.MeshBasicMaterial({ color: 0x20ff40 });
  navL.position.set(4.35, -0.15, 0.55); navR.position.set(-4.35, -0.15, 0.55); g.add(navL, navR);
  g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  g.userData.prop = prop; g.userData.nav = [navL, navR];
  return g;
}

export class Sky {
  constructor(game, { plane = '#ff4a3a', ring = '#ffd23f', boost = '#3fe0ff', clouds = 1 } = {}) {
    this.game = game; this.root = new THREE.Group(); game.scene.add(this.root); this.t = 0;
    this.ringColor = new THREE.Color(ring); this.boostColor = new THREE.Color(boost);
    // terrain
    const geo = new THREE.PlaneGeometry(SIZE, SIZE, SEG, SEG); geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position, col = new Float32Array(pos.count * 3), c = new THREE.Color(), e = SIZE / SEG;
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i), h = height(x, z), sl = Math.hypot(height(x + e, z) - h, height(x, z + e) - h) / e;
      pos.setY(i, h); terrainColor(h + (rnd() - 0.5) * 1.5, sl, c); col.set([c.r, c.g, c.b], i * 3);
    }
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals();
    const land = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, flatShading: true })); land.receiveShadow = true; land.name = 'terrain'; this.root.add(land);
    // water: a wide, slightly see-through sheet so reefs and shallows glow turquoise
    const wmat = new THREE.MeshStandardMaterial({ color: 0x1a8fb8, roughness: 0.12, metalness: 0.1, transparent: true, opacity: 0.72 });
    this.wUni = { uTime: { value: 0 } };
    wmat.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, this.wUni);
      sh.vertexShader = 'varying vec3 vW;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvW = (modelMatrix * vec4(position, 1.0)).xyz;');
      sh.fragmentShader = 'uniform float uTime; varying vec3 vW;\n' + sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
        vec2 cell = floor(vW.xz * 0.6 + vec2(uTime * 0.7, uTime * 0.3));
        float sp = step(0.997, fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453)) * (1.0 - smoothstep(80.0, 260.0, length(vW - cameraPosition)));
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0), sp * 0.7);`);
    };
    const water = new THREE.Mesh(new THREE.PlaneGeometry(SIZE * 3, SIZE * 3), wmat); water.rotation.x = -Math.PI / 2; water.position.y = 0; water.name = 'water'; this.root.add(water);
    // trees on the green bands
    const trunk = new THREE.CylinderGeometry(0.4, 0.6, 5, 6); trunk.translate(0, 2.5, 0);
    const crown = new THREE.ConeGeometry(3, 8, 7); crown.translate(0, 8, 0);
    const pts = [];
    for (let k = 0; k < 9000 && pts.length < 1400; k++) { const s = ISLANDS[Math.floor(rnd() * ISLANDS.length)], a = rnd() * 6.283, d = Math.sqrt(rnd()) * s.r, x = s.x + Math.cos(a) * d, z = s.z + Math.sin(a) * d, h = height(x, z); if (h > 4 && h < 85 && Math.hypot(height(x + 3, z) - h, height(x, z + 3) - h) / 3 < 0.6) pts.push([x, h, z, 0.7 + rnd() * 0.7]); }
    const tI = new THREE.InstancedMesh(trunk, new THREE.MeshStandardMaterial({ color: 0x6a4a2a, roughness: 1 }), pts.length), cI = new THREE.InstancedMesh(crown, new THREE.MeshStandardMaterial({ color: 0x2f7d3a, roughness: 0.9, flatShading: true }), pts.length);
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), sv = new THREE.Vector3(), cc = new THREE.Color();
    pts.forEach(([x, h, z, s], i) => { m.compose(new THREE.Vector3(x, h - 0.5, z), q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rnd() * 6), sv.set(s, s, s)); tI.setMatrixAt(i, m); cI.setMatrixAt(i, m); cI.setColorAt(i, cc.setHSL(0.28 + rnd() * 0.08, 0.5, 0.25 + rnd() * 0.12)); });
    tI.castShadow = cI.castShadow = true; this.root.add(tI, cI);
    // clouds: clusters of soft white puffs
    const puff = new THREE.IcosahedronGeometry(1, 2), cm = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, transparent: true, opacity: 0.92, flatShading: true });
    this.clouds = [];
    for (let k = 0; k < Math.round(46 * clouds); k++) {
      const grp = new THREE.Group(), n = 4 + Math.floor(rnd() * 5);
      for (let j = 0; j < n; j++) { const p = new THREE.Mesh(puff, cm), s = 10 + rnd() * 14; p.scale.set(s * 1.4, s * 0.8, s); p.position.set((j - n / 2) * 14 + rnd() * 8, rnd() * 6, rnd() * 14); grp.add(p); }
      grp.position.set((rnd() - 0.5) * 1600, 150 + rnd() * 160, (rnd() - 0.5) * 1600); grp.rotation.y = rnd() * 6; this.root.add(grp); this.clouds.push(grp);
    }
    // the plane, its trail, the rings and the guide arrow
    this.plane = castInto('plane', buildPlane(plane)); this.plane.userData.body = true; this.root.add(this.plane);
    this.trailMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.55, depthWrite: false }); this.trail = []; this.trailGeo = new THREE.SphereGeometry(0.35, 6, 4); this.trailT = 0;
    this.ringMeshes = [];
    const arrowGeo = new THREE.ConeGeometry(0.5, 1.6, 10); arrowGeo.rotateX(Math.PI / 2);
    this.arrow = new THREE.Mesh(arrowGeo, new THREE.MeshBasicMaterial({ color: ring, transparent: true, opacity: 0.85 })); this.root.add(this.arrow);
    this.burst = [];
  }
  setRings(rings) {
    for (const r of this.ringMeshes) this.root.remove(r.g); this.ringMeshes = [];
    for (const r of rings) {
      const g = new THREE.Group(), col = r.boost ? this.boostColor : this.ringColor;
      const torus = new THREE.Mesh(new THREE.TorusGeometry(r.r, 0.55, 12, 48), new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 0.6, roughness: 0.35, metalness: 0.3 }));
      const inner = new THREE.Mesh(new THREE.CircleGeometry(r.r - 0.5, 40), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.08, side: THREE.DoubleSide, depthWrite: false }));
      g.add(torus, inner); g.position.set(r.x, r.y, r.z); g.lookAt(r.x + r.nx, r.y + r.ny, r.z + r.nz); this.root.add(g);
      // a thin pylon to the ground or sea so the ring reads at a distance
      const gy = Math.max(0, height(r.x, r.z)); const pyl = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, r.y - r.r - gy), new THREE.MeshStandardMaterial({ color: 0xdddddd, roughness: 0.6 })); pyl.position.set(r.x, (r.y - r.r + gy) / 2, r.z); this.root.add(pyl);
      this.ringMeshes.push({ g, torus, inner, pyl, r });
    }
  }
  passBurst(r) {
    for (let k = 0; k < 24; k++) { const a = k / 24 * Math.PI * 2, m = new THREE.Mesh(this.trailGeo, new THREE.MeshBasicMaterial({ color: r.boost ? this.boostColor : this.ringColor, transparent: true, depthWrite: false })); m.position.set(r.x, r.y, r.z); m.userData.v = new THREE.Vector3(Math.cos(a), Math.sin(a), 0).applyQuaternion(this.ringMeshes[r.i].g.quaternion).multiplyScalar(18); m.userData.life = 0.8; this.root.add(m); this.burst.push(m); }
  }
  update(dt, fl) {
    this.t += dt; this.wUni.uTime.value = this.t;
    // plane pose: yaw, then pitch, then roll (three's YXZ order with the pitch sign flipped for nose-up)
    this.plane.position.set(fl.p.x, fl.p.y, fl.p.z); this.plane.rotation.set(-fl.pitch, fl.yaw, fl.roll, 'YXZ');
    this.plane.userData.prop.rotation.z += dt * (30 + fl.speed);
    for (const [i, n] of this.plane.userData.nav.entries()) n.visible = Math.sin(this.t * 6 + i * 3) > -0.3;
    // smoke trail
    this.trailT -= dt;
    if (this.trailT <= 0 && !fl.crashed) { this.trailT = 0.04; const f = forward(fl.yaw, fl.pitch), m = new THREE.Mesh(this.trailGeo, this.trailMat.clone()); m.position.set(fl.p.x - f.x * 3.6, fl.p.y - f.y * 3.6 + 0.2, fl.p.z - f.z * 3.6); m.userData.life = 1.6; this.root.add(m); this.trail.push(m); if (fl.boost > 0) m.material.color.copy(this.boostColor); }
    for (const m of this.trail) { m.userData.life -= dt; m.scale.setScalar(1 + (1.6 - m.userData.life) * 1.1); m.material.opacity = Math.max(0, m.userData.life / 1.6 * 0.35); }
    while (this.trail.length && this.trail[0].userData.life <= 0) { const m = this.trail.shift(); this.root.remove(m); m.material.dispose(); }
    for (const m of this.burst) { m.userData.life -= dt; m.position.addScaledVector(m.userData.v, dt); m.material.opacity = Math.max(0, m.userData.life / 0.8); }
    while (this.burst.length && this.burst[0].userData.life <= 0) { const m = this.burst.shift(); this.root.remove(m); m.material.dispose(); }
    // rings: next one pulses, passed ones shrink away, later ones dim
    for (const rm of this.ringMeshes) {
      const isNext = rm.r.i === fl.next, k = rm.r.passed ? 0 : isNext ? 1 : rm.r.i === fl.next + 1 ? 0.55 : 0.3;
      const s = rm.r.passed ? Math.max(0.001, rm.g.scale.x - dt * 3) : isNext ? 1 + Math.sin(this.t * 5) * 0.04 : 1;
      rm.g.scale.setScalar(s); rm.g.visible = s > 0.01; rm.pyl.visible = !rm.r.passed;
      rm.torus.material.emissiveIntensity = 0.25 + k * 1.1; rm.inner.material.opacity = isNext ? 0.14 : 0.04; rm.g.rotation.z += dt * (isNext ? 0.8 : 0.2);
    }
    // guide arrow floats ahead of the nose and points at the next ring
    const tgt = fl.target;
    if (tgt && !fl.finished) { const f = forward(fl.yaw, fl.pitch); this.arrow.visible = true; this.arrow.position.set(fl.p.x + f.x * 9, fl.p.y + f.y * 9 + 2.6, fl.p.z + f.z * 9); this.arrow.lookAt(tgt.x, tgt.y, tgt.z); }
    else this.arrow.visible = false;
    for (const c of this.clouds) { c.position.x += dt * 2.5; if (c.position.x > 900) c.position.x = -900; }
  }
}
