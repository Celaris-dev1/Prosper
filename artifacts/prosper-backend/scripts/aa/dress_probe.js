(() => { let done = false; const tick = () => { const g = window.__prosperGame; if (!done && g && g.assets && g.scene && performance.now() > 4000) { done = true; try { dress(g); } catch (e) { console.error('dress', e.message); } } if (!done) requestAnimationFrame(tick); }; requestAnimationFrame(tick);
function dress(g) { const A = g.assets, T = g.scene.constructor; const tiles = []; g.scene.traverse((o) => { if (/block-grass-large/.test(o.name || '') && !o.isMesh) tiles.push(o); });
  console.log('dress tiles', tiles.length, [...A.gltf.keys()].join(','));
  let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647; const names = ['tree', 'tree-pine', 'flowers', 'rocks'].filter((n) => A.has(n));
  for (const t of tiles) { const b = new (Object.getPrototypeOf(t.position).constructor === undefined ? Object : t.position.constructor)(); }
  import('three').then((THREE) => { for (const t of tiles) { const box = new THREE.Box3().setFromObject(t); const sz = box.getSize(new THREE.Vector3());
    for (let i = 0; i < 2; i++) { const n = names[Math.floor(r() * names.length)]; const edge = r() < 0.5 ? -1 : 1, along = r() - 0.5;
      const side = i === 0 ? -1 : 1; const x = side > 0 ? box.max.x - sz.x * .1 : box.min.x + sz.x * .1; const z = box.min.z + (along + .5) * sz.z;
      const m = A.model(n, { height: (/tree/.test(n) ? 1.1 + r() * .5 : 0.35 + r() * .25) * Math.min(sz.x, sz.z) / 2 }); m.position.set(x, box.max.y, z); m.rotation.y = r() * 6.28; g.scene.add(m); } } }).catch((e) => console.error('dress import', e.message)); } })();
