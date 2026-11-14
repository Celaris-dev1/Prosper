// The model kit: well-proportioned, smooth-shaded building blocks and whole creature archetypes for the model shop's
// factories. The shop prepends this file to every factory it writes, so a factory calls `const K = __kit(THREE)` and
// starts from `K.quadruped({...})` instead of stacking boxes. Why: the AA judges rated the shop's primitive stacks as
// "programmer art" (models 2-4 of 10); creatures built from tapered, overlapping, smooth parts read as authored.
// Every archetype returns a Group with feet on y = 0, centred, facing +Z, and userData.parts for the game to animate.
function __kit(THREE) {
  const V = (a) => new THREE.Vector3(a[0], a[1], a[2]);
  const mats = new Map();
  const K = {};
  K.mat = (hex, o = {}) => {
    const key = hex + JSON.stringify(o);
    if (!mats.has(key)) mats.set(key, new THREE.MeshStandardMaterial({ color: hex, roughness: o.rough ?? 0.62, metalness: o.metal ?? 0, flatShading: !!o.flat, emissive: o.glow ? hex : 0x000000, emissiveIntensity: o.glow ? 0.9 : 0 }));
    return mats.get(key);
  };
  const m = (c) => (c && c.isMaterial ? c : K.mat(c ?? 0xcccccc));
  const mesh = (geo, mat) => { const x = new THREE.Mesh(geo, m(mat)); x.castShadow = true; x.receiveShadow = true; return x; };
  // a smooth ellipsoid of radii rx, ry, rz
  K.blob = (rx, ry, rz, mat, at = [0, 0, 0]) => { const x = mesh(new THREE.SphereGeometry(1, 20, 14), mat); x.scale.set(rx, ry, rz); x.position.copy(V(at)); return x; };
  // a tapered limb between two points, rounded at both ends
  K.limb = (a, b, r0, r1, mat) => {
    const g = new THREE.Group(), A = V(a), B = V(b), d = B.clone().sub(A), len = d.length();
    const c = mesh(new THREE.CylinderGeometry(r1, r0, len, 12, 1), mat);
    c.position.copy(A).addScaledVector(d, 0.5);
    c.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
    g.add(c, K.blob(r0, r0, r0, mat, a), K.blob(r1, r1, r1, mat, b));
    return g;
  };
  // a smooth chain through points with radii tapering r0 -> r1 (tails, tentacles, necks, horns)
  K.chain = (pts, r0, r1, mat) => {
    const g = new THREE.Group();
    for (let i = 0; i < pts.length - 1; i++) {
      const t0 = i / (pts.length - 1), t1 = (i + 1) / (pts.length - 1);
      g.add(K.limb(pts[i], pts[i + 1], r0 + (r1 - r0) * t0, r0 + (r1 - r0) * t1, mat));
    }
    return g;
  };
  K.cone = (r, h, mat, at = [0, 0, 0], rot = [0, 0, 0], seg = 10) => { const x = mesh(new THREE.ConeGeometry(r, h, seg), mat); x.position.copy(V(at)); x.rotation.set(rot[0], rot[1], rot[2]); return x; };
  K.box = (w, h, d, mat, at = [0, 0, 0], rot = [0, 0, 0]) => { const x = mesh(new THREE.BoxGeometry(w, h, d), mat); x.position.copy(V(at)); x.rotation.set(rot[0], rot[1], rot[2]); return x; };
  K.cyl = (rt, rb, h, mat, at = [0, 0, 0], rot = [0, 0, 0], seg = 16) => { const x = mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat); x.position.copy(V(at)); x.rotation.set(rot[0], rot[1], rot[2]); return x; };
  // a lathe (vases, bottles, coins, towers, mushrooms): profile = [[radius, y], ...] from bottom to top
  K.lathe = (profile, mat, seg = 24) => mesh(new THREE.LatheGeometry(profile.map(([r, y]) => new THREE.Vector2(r, y)), seg), mat);
  // two eyes with highlights on a head of radius r, looking +Z
  K.eyes = (r, { gap = 0.42, y = 0.15, size = 0.22, white = true, color = 0x1a1a1a } = {}) => {
    const g = new THREE.Group();
    for (const s of [-1, 1]) {
      const at = [s * r * gap, r * y, r * Math.sqrt(Math.max(0.05, 1 - gap * gap - y * y)) * 0.9];   // seated on the head's surface
      if (white) g.add(K.blob(r * size, r * size * 1.1, r * size * 0.45, 0xffffff, at));
      g.add(K.blob(r * size * 0.62, r * size * 0.7, r * size * 0.3, color, [at[0], at[1], at[2] + r * size * 0.3]));
      g.add(K.blob(r * size * 0.16, r * size * 0.16, r * size * 0.1, 0xffffff, [at[0] + r * size * 0.18, at[1] + r * size * 0.22, at[2] + r * size * 0.48]));
    }
    return g;
  };
  const joint = (parent, at) => { const j = new THREE.Group(); j.position.copy(V(at)); parent.add(j); return j; };

  // Four-legged animal. size = shoulder height. ears: 'pointy' | 'round' | 'floppy' | 'none'; tail: 'bushy' | 'thin' | 'stub' | 'none'
  K.quadruped = (o = {}) => {
    const s = o.size ?? 0.8, c = o.color ?? 0xd9772b, belly = o.belly ?? 0xf3e6d0, dark = o.dark ?? 0x2a2018;
    const len = (o.length ?? 1.25) * s, legH = (o.legs ?? 0.55) * s, bodyR = 0.32 * s * (o.bulk ?? 1);
    const g = new THREE.Group(), parts = {};
    const by = legH + bodyR * 0.75;
    g.add(K.blob(len * 0.5, bodyR, bodyR * 0.95, c, [0, by, 0]));
    g.add(K.blob(len * 0.36, bodyR * 0.62, bodyR * 0.8, belly, [0, by - bodyR * 0.35, 0.02 * s]));
    // legs at the joints, each a group for the game to swing
    const lx = bodyR * 0.62, lz = len * 0.34;
    for (const [n, x, z] of [['legFL', -lx, lz], ['legFR', lx, lz], ['legBL', -lx, -lz], ['legBR', lx, -lz]]) {
      const j = joint(g, [x, by - bodyR * 0.2, z]);
      j.add(K.limb([0, 0, 0], [0, -(by - bodyR * 0.2) + 0.06 * s, 0.02 * s], 0.1 * s, 0.065 * s, c));
      j.add(K.blob(0.08 * s, 0.05 * s, 0.11 * s, o.paws ?? dark, [0, -(by - bodyR * 0.2) + 0.045 * s, 0.04 * s]));
      parts[n] = j;
    }
    // neck and head
    const hr = (o.head ?? 0.3) * s;
    const head = joint(g, [0, by + bodyR * 0.75, len * 0.5]);
    head.add(K.limb([0, -bodyR * 0.6, -0.1 * s], [0, 0, 0], bodyR * 0.6, hr * 0.6, c));
    head.add(K.blob(hr, hr * 0.9, hr * 0.95, c, [0, hr * 0.2, hr * 0.3]));
    const sn = o.snout ?? 0.6;
    if (sn > 0) {
      head.add(K.blob(hr * 0.42, hr * 0.36, hr * sn, c, [0, hr * 0.02, hr * (0.9 + sn * 0.5)]));
      head.add(K.blob(hr * 0.34, hr * 0.22, hr * sn * 0.8, belly, [0, -hr * 0.12, hr * (0.92 + sn * 0.45)]));
      head.add(K.blob(hr * 0.13, hr * 0.1, hr * 0.1, dark, [0, hr * 0.12, hr * (0.9 + sn * 1.0)]));
    }
    const eyes = K.eyes(hr, { gap: 0.45, y: 0.45, size: 0.2 }); eyes.position.set(0, hr * 0.2, hr * 0.3); head.add(eyes);
    const ears = o.ears ?? 'pointy';
    for (const sd of [-1, 1]) {
      if (ears === 'pointy') { head.add(K.cone(hr * 0.4, hr * 1.0, c, [sd * hr * 0.52, hr * 1.05, hr * 0.15], [0, 0, -sd * 0.28], 4)); head.add(K.cone(hr * 0.18, hr * 0.5, dark, [sd * hr * 0.52, hr * 1.02, hr * 0.24], [0, 0, -sd * 0.28], 4)); }
      else if (ears === 'round') head.add(K.blob(hr * 0.32, hr * 0.32, hr * 0.12, c, [sd * hr * 0.62, hr * 0.95, hr * 0.1]));
      else if (ears === 'floppy') head.add(K.blob(hr * 0.2, hr * 0.5, hr * 0.12, o.earColor ?? dark, [sd * hr * 0.9, hr * 0.2, hr * 0.1]));
    }
    parts.head = head;
    const tail = o.tail ?? 'bushy';
    if (tail !== 'none') {
      const t = joint(g, [0, by + bodyR * 0.2, -len * 0.48]);
      if (tail === 'bushy') { t.add(K.chain([[0, 0, 0], [0, 0.18 * s, -0.25 * s], [0, 0.3 * s, -0.55 * s], [0, 0.26 * s, -0.8 * s]], 0.09 * s, 0.17 * s, c)); t.add(K.blob(0.13 * s, 0.12 * s, 0.16 * s, o.tailTip ?? belly, [0, 0.25 * s, -0.88 * s])); }
      else if (tail === 'thin') t.add(K.chain([[0, 0, 0], [0, 0.05 * s, -0.3 * s], [0, -0.05 * s, -0.6 * s]], 0.05 * s, 0.025 * s, c));
      else t.add(K.blob(0.08 * s, 0.08 * s, 0.08 * s, c, [0, 0, -0.04 * s]));
      parts.tail = t;
    }
    g.userData.parts = parts;
    return g;
  };

  // Person or humanoid. height = total. o.outfit / o.skin / o.hair colours; hat: 'none'|'cap'|'helmet'|'hood'|'crown';
  // tool: 'none'|'sword'|'gun'|'axe'|'staff'; build: 0.8 thin .. 1.3 bulky; head: relative head size (chibi 1.4)
  K.biped = (o = {}) => {
    const H = o.height ?? 1.8, b = o.build ?? 1, hs = o.head ?? 1.15;
    const skin = o.skin ?? 0xf0c4a0, outfit = o.outfit ?? 0x3a6ea5, pants = o.pants ?? 0x2f3442, boots = o.boots ?? 0x3a2a20, hair = o.hair ?? 0x3b2a1a;
    const g = new THREE.Group(), parts = {};
    const legH = H * 0.42, torsoH = H * 0.3, hr = H * 0.085 * hs;
    for (const [n, sd] of [['legL', -1], ['legR', 1]]) {
      const j = joint(g, [sd * 0.1 * H * b, legH, 0]);
      j.add(K.limb([0, 0, 0], [0, -legH * 0.52, 0.01 * H], 0.065 * H * b, 0.055 * H * b, pants));
      j.add(K.limb([0, -legH * 0.52, 0.01 * H], [0, -legH + 0.06 * H, 0], 0.055 * H * b, 0.048 * H * b, pants));
      j.add(K.blob(0.06 * H * b, 0.045 * H, 0.095 * H, boots, [0, -legH + 0.04 * H, 0.03 * H]));
      parts[n] = j;
    }
    const torso = joint(g, [0, legH, 0]);
    torso.add(K.blob(0.15 * H * b, torsoH * 0.62, 0.1 * H * b, outfit, [0, torsoH * 0.5, 0]));
    torso.add(K.blob(0.13 * H * b, 0.05 * H, 0.09 * H * b, o.belt ?? 0x2a1d14, [0, torsoH * 0.08, 0]));
    if (o.armor) torso.add(K.blob(0.16 * H * b, torsoH * 0.36, 0.11 * H * b, o.armor, [0, torsoH * 0.72, 0.01 * H]));
    for (const [n, sd] of [['armL', -1], ['armR', 1]]) {
      const j = joint(torso, [sd * 0.17 * H * b, torsoH * 0.88, 0]);
      j.add(K.blob(0.06 * H * b, 0.055 * H, 0.06 * H * b, o.armor ?? outfit, [0, 0, 0]));
      j.add(K.limb([0, 0, 0], [sd * 0.02 * H, -torsoH * 0.55, 0.01 * H], 0.045 * H * b, 0.038 * H * b, outfit));
      j.add(K.limb([sd * 0.02 * H, -torsoH * 0.55, 0.01 * H], [sd * 0.02 * H, -torsoH * 1.0, 0.04 * H], 0.038 * H * b, 0.032 * H * b, o.sleeves ?? skin));
      j.add(K.blob(0.04 * H, 0.045 * H, 0.04 * H, o.gloves ?? skin, [sd * 0.02 * H, -torsoH * 1.06, 0.05 * H]));
      parts[n] = j;
    }
    const head = joint(torso, [0, torsoH * 1.02, 0]);
    head.add(K.limb([0, -0.02 * H, 0], [0, 0.04 * H, 0], 0.04 * H, 0.04 * H, skin));
    head.add(K.blob(hr, hr * 1.08, hr, skin, [0, hr * 1.05, 0]));
    const eyes = K.eyes(hr, { gap: 0.38, y: 0.1, size: 0.17 }); eyes.position.set(0, hr * 1.05, 0); head.add(eyes);
    head.add(K.blob(hr * 0.12, hr * 0.14, hr * 0.12, skin, [0, hr * 0.92, hr * 0.98]));
    const hat = o.hat ?? 'none';
    if (hat !== 'helmet' && hat !== 'hood') head.add(K.blob(hr * 1.06, hr * 0.62, hr * 1.04, hair, [0, hr * 1.5, -hr * 0.08]));
    if (hat === 'cap') { head.add(K.cyl(hr * 1.02, hr * 1.06, hr * 0.4, o.hatColor ?? outfit, [0, hr * 1.75, 0])); head.add(K.box(hr * 1.2, hr * 0.06, hr * 0.7, o.hatColor ?? outfit, [0, hr * 1.58, hr * 0.8])); }
    if (hat === 'helmet') { head.add(K.blob(hr * 1.12, hr * 1.0, hr * 1.12, o.hatColor ?? 0x9aa3ad, [0, hr * 1.35, 0])); head.add(K.box(hr * 1.4, hr * 0.12, hr * 0.1, o.hatColor ?? 0x9aa3ad, [0, hr * 1.0, hr * 1.05])); if (o.plume) head.add(K.chain([[0, hr * 2.2, 0], [0, hr * 2.5, -hr * 0.5], [0, hr * 2.2, -hr * 1.1]], hr * 0.18, hr * 0.08, o.plume)); }
    if (hat === 'hood') head.add(K.blob(hr * 1.2, hr * 1.25, hr * 1.18, o.hatColor ?? outfit, [0, hr * 1.25, -hr * 0.18]));
    if (hat === 'crown') for (let i = 0; i < 5; i++) { const a = (i / 5) * Math.PI * 2; head.add(K.cone(hr * 0.16, hr * 0.45, o.hatColor ?? 0xf2c230, [Math.sin(a) * hr * 0.75, hr * 2.05, Math.cos(a) * hr * 0.75])); }
    parts.head = head;
    const tool = o.tool ?? 'none', hand = parts.armR, tc = o.toolColor ?? 0xc9ced6;
    const tp = [0.02 * H, -torsoH * 1.06, 0.05 * H];
    if (tool === 'sword') { hand.add(K.box(0.05 * H, 0.5 * H, 0.012 * H, tc, [tp[0], tp[1] + 0.28 * H, tp[2] + 0.02 * H])); hand.add(K.box(0.16 * H, 0.025 * H, 0.04 * H, o.accent ?? 0xc9a227, [tp[0], tp[1] + 0.03 * H, tp[2]])); }
    if (tool === 'axe') { hand.add(K.cyl(0.015 * H, 0.015 * H, 0.5 * H, 0x7a5230, [tp[0], tp[1] + 0.15 * H, tp[2]])); hand.add(K.box(0.03 * H, 0.12 * H, 0.16 * H, tc, [tp[0], tp[1] + 0.36 * H, tp[2] + 0.07 * H])); }
    if (tool === 'staff') { hand.add(K.cyl(0.018 * H, 0.018 * H, 0.95 * H, 0x6b4a2b, [tp[0], tp[1] + 0.3 * H, tp[2]])); hand.add(K.blob(0.05 * H, 0.05 * H, 0.05 * H, K.mat(o.accent ?? 0x66ccff, { glow: true }), [tp[0], tp[1] + 0.8 * H, tp[2]])); }
    if (tool === 'gun') { hand.add(K.box(0.05 * H, 0.08 * H, 0.32 * H, 0x2b2f36, [tp[0], tp[1] + 0.02 * H, tp[2] + 0.14 * H])); hand.add(K.cyl(0.018 * H, 0.018 * H, 0.14 * H, 0x1a1c20, [tp[0], tp[1] + 0.04 * H, tp[2] + 0.34 * H], [Math.PI / 2, 0, 0])); }
    if (o.cape) torso.add(K.box(0.3 * H * b, torsoH * 1.5, 0.02 * H, o.cape, [0, torsoH * 0.2, -0.11 * H * b], [0.12, 0, 0]));
    if (o.backpack) torso.add(K.blob(0.11 * H, 0.14 * H, 0.06 * H, o.backpack, [0, torsoH * 0.55, -0.12 * H * b]));
    g.userData.parts = parts;
    return g;
  };

  // Beetle, ant, spider-like bug: six (or eight) jointed legs, a shell, a head with mandibles or antennae.
  K.bug = (o = {}) => {
    const s = o.size ?? 0.6, shell = o.color ?? 0x2c6b3a, under = o.under ?? 0x1c1c22, acc = o.accent ?? 0xffc23a;
    const g = new THREE.Group(), parts = {}, h = 0.32 * s;
    g.add(K.blob(0.42 * s, 0.26 * s, 0.55 * s, shell, [0, h + 0.1 * s, -0.05 * s]));
    g.add(K.box(0.012 * s, 0.24 * s, 0.9 * s, under, [0, h + 0.25 * s, -0.05 * s]));
    g.add(K.blob(0.36 * s, 0.14 * s, 0.48 * s, under, [0, h - 0.02 * s, -0.05 * s]));
    const head = joint(g, [0, h + 0.05 * s, 0.48 * s]);
    head.add(K.blob(0.2 * s, 0.16 * s, 0.17 * s, under, [0, 0, 0.05 * s]));
    for (const sd of [-1, 1]) {
      head.add(K.blob(0.06 * s, 0.06 * s, 0.05 * s, acc, [sd * 0.12 * s, 0.06 * s, 0.17 * s]));
      if (o.mandibles !== false) head.add(K.chain([[sd * 0.08 * s, -0.06 * s, 0.18 * s], [sd * 0.13 * s, -0.07 * s, 0.32 * s], [sd * 0.04 * s, -0.07 * s, 0.4 * s]], 0.035 * s, 0.015 * s, o.mandibleColor ?? acc));
      head.add(K.chain([[sd * 0.08 * s, 0.12 * s, 0.12 * s], [sd * 0.2 * s, 0.35 * s, 0.3 * s], [sd * 0.3 * s, 0.45 * s, 0.25 * s]], 0.018 * s, 0.01 * s, under));
    }
    parts.head = head;
    const n = o.legs ?? 6;
    for (let i = 0; i < n / 2; i++) for (const sd of [-1, 1]) {
      const z = 0.25 * s - i * (0.5 * s / Math.max(1, n / 2 - 1));
      const j = joint(g, [sd * 0.3 * s, h, z]);
      j.add(K.chain([[0, 0, 0], [sd * 0.25 * s, 0.12 * s, 0], [sd * 0.42 * s, -h + 0.02 * s, z * 0.3]], 0.035 * s, 0.02 * s, under));
      parts[`leg${i}${sd < 0 ? 'L' : 'R'}`] = j;
    }
    g.userData.parts = parts;
    return g;
  };

  // Fish, shark, dolphin, or other swimmer: body along Z, tail fin, dorsal fin, side fins.
  K.fish = (o = {}) => {
    const s = o.size ?? 1, c = o.color ?? 0x5b7d99, belly = o.belly ?? 0xe8eef2;
    const g = new THREE.Group(), parts = {}, y = 0.35 * s * (o.bulk ?? 1);
    g.add(K.blob(0.28 * s * (o.bulk ?? 1), y, 0.8 * s, c, [0, y, 0]));
    g.add(K.blob(0.24 * s * (o.bulk ?? 1), y * 0.6, 0.7 * s, belly, [0, y * 0.7, 0.03 * s]));
    const eyes = K.eyes(0.3 * s, { gap: 0.62, y: 0.2, size: o.cute ? 0.26 : 0.14 }); eyes.position.set(0, y, 0.38 * s); g.add(eyes);
    g.add(K.cone(0.12 * s, (o.dorsal ?? 0.4) * s, c, [0, y * 1.9, -0.05 * s], [-0.35, 0, 0], 4));
    for (const sd of [-1, 1]) g.add(K.cone(0.05 * s, 0.32 * s, c, [sd * 0.3 * s, y * 0.7, 0.2 * s], [0.4, 0, sd * 1.2], 4));
    const tail = joint(g, [0, y, -0.75 * s]);
    tail.add(K.cone(0.1 * s, 0.4 * s, c, [0, 0.15 * s, -0.12 * s], [-0.9, 0, 0], 4));
    tail.add(K.cone(0.1 * s, 0.35 * s, c, [0, -0.12 * s, -0.1 * s], [-2.3, 0, 0], 4));
    parts.tail = tail;
    if (o.teeth) for (let i = -2; i <= 2; i++) g.add(K.cone(0.025 * s, 0.07 * s, 0xffffff, [i * 0.05 * s, y * 0.72, 0.76 * s], [Math.PI, 0, 0], 4));
    g.userData.parts = parts;
    return g;
  };
  return K;
}
