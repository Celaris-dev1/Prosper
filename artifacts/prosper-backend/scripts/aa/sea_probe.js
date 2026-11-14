(() => { let done = false; const tick = () => { const g = window.__prosperGame; if (!done && g && g.scene && performance.now() > 4000) { done = true; import('three').then((T) => sea(g, T)).catch((e) => console.error('sea', e.message)); } if (!done) requestAnimationFrame(tick); }; requestAnimationFrame(tick);
function sea(g, T) {
  const b = new T.Box3(); g.scene.traverse((o) => { if (o.isMesh && !o.userData.backdrop && /block/.test((o.parent && o.parent.name) || o.name || '')) b.expandByObject(o); });
  if (b.isEmpty()) b.setFromObject(g.scene);
  const y = b.min.y - 5, c = b.getCenter(new T.Vector3());
  const geo = new T.PlaneGeometry(1200, 1200, 120, 120); geo.rotateX(-Math.PI / 2);
  const p = geo.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, Math.sin(p.getX(i) * .15) * .25 + Math.cos(p.getZ(i) * .12) * .25);
  geo.computeVertexNormals();
  const m = new T.Mesh(geo, new T.MeshStandardMaterial({ color: 0x2f7fc4, roughness: .18, metalness: .05, flatShading: true }));
  m.position.set(c.x, y, c.z); m.receiveShadow = true; m.userData.backdrop = true; g.scene.add(m);
  if (g.scene.fog) { g.scene.fog.color.set(0xbfe3f7); }
  // distant shore hills
  for (let i = 0; i < 14; i++) { const a = i / 14 * 6.283, d = 140 + (i % 3) * 30; const h = new T.Mesh(new T.ConeGeometry(25 + (i % 4) * 8, 18 + (i % 5) * 6, 7), new T.MeshStandardMaterial({ color: 0x4f9a5a, flatShading: true, roughness: 1 }));
    h.position.set(c.x + Math.cos(a) * d, y + 4, c.z + Math.sin(a) * d); h.userData.backdrop = true; g.scene.add(h); }
}})();
