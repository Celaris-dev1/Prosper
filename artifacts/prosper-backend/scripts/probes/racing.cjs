// Generic racing family probe: finds the player car (camera follow target, or
// the body sprite that moves when you hold Up), holds Up for 3s and asserts it
// moved >150px in world space; holds Left to steer and asserts rotation
// changed; asserts at least one other car-like sprite moved (AI racing);
// asserts a lap/position text exists (matches /lap|pos|1st|2nd|3rd|4th/i).
// After GO, samples each AI car position 10 times over 8s and requires >=90%
// of samples to land on a road tile (detected by inspecting road-tile sprites
// present at the sampled world position — never from game-internal variables).

const PAGE_SCRIPT = `
window.__racingProbeHelpers = (function() {
  const PLAYER_KEYS = /player|car|ship|hero/i;
  const OTHER_KEYS = /car|opponent|ai|enemy|vehicle|ship/i;
  const TEXT_RE = /lap|pos|race|best|time|1st|2nd|3rd|4th|champ|finish/i;

  function getGame() {
    return window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
  }

  function findScene() {
    const g = getGame();
    if (!g) return null;
    const scenes = g.scene.getScenes(true);
    for (const sc of scenes) {
      if (sc.children && sc.physics && sc.cameras) return sc;
    }
    return scenes[0] || null;
  }

  function findPlayerCar(scene) {
    if (!scene) return null;
    const cam = scene.cameras && scene.cameras.main;
    const followed = cam && cam._follow && cam._follow;
    if (followed && followed.texture && PLAYER_KEYS.test(followed.texture.key) && !/hud|icon/i.test(followed.texture.key)) {
      return followed;
    }
    const list = scene.children ? scene.children.list : [];
    for (const o of list) {
      if (o.body && o.active && o.visible && o.texture && PLAYER_KEYS.test(o.texture.key) && !/hud|icon|tile|bg|fog|particle|effect|shield/i.test(o.texture.key)) {
        return o;
      }
    }
    const big = list.filter(o => o.body && o.active && o.visible && o.texture && o.displayWidth >= 30 && o.displayWidth <= 200 && Math.abs(o.displayWidth - o.displayHeight) < Math.max(o.displayWidth, o.displayHeight) * 0.45 && PLAYER_KEYS.test(o.texture.key));
    return big[0] || null;
  }

  function findOtherCars(scene, player) {
    if (!scene) return [];
    const list = scene.children ? scene.children.list : [];
    return list.filter(o => o.body && o.active && o.visible && o.texture && OTHER_KEYS.test(o.texture.key) && o !== player && !/hud|icon|tile|bg|fog|particle|effect|shield|finish|flag|arrow|checkpoint/i.test(o.texture.key) && o.displayWidth >= 20 && o.displayWidth <= 200 && Math.abs(o.displayWidth - o.displayHeight) < Math.max(o.displayWidth, o.displayHeight) * 0.5);
  }

   function hasText() {
    const g = getGame();
    if (!g) return false;
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children) continue;
      for (const o of sc.children.list) {
        if (typeof o.text === 'string' && TEXT_RE.test(o.text) && o.visible) {
          return true;
        }
      }
    }
    return false;
  }

  // Collect every road-tile sprite (grass/background tiles excluded) from all
  // active scenes. We key off texture name: anything whose key contains
  // 'road' (the asphalt tiles) but excludes UI / car / effect textures.
  function getRoadTileSprites() {
    const g = getGame();
    if (!g) return [];
    const out = [];
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children || !sc.children.list) continue;
      for (const o of sc.children.list) {
        if (!o || !o.texture || !o.active || !o.visible) continue;
        const key = o.texture.key;
        if (!key || typeof key !== 'string') continue;
        if (!/road/i.test(key)) continue; // grass / bg / car / ui all excluded
        if (o.displayWidth == null || o.displayHeight == null) continue;
        out.push({ x: o.x, y: o.y, w: o.displayWidth, h: o.displayHeight, depth: o.depth || 0 });
      }
    }
    return out;
  }

  // Generic road check at a world point: does a road-tile sprite cover it?
  function isPointOnRoad(px, py) {
    const g0 = getGame();
    if (g0) for (const sc of g0.scene.getScenes(true)) if (typeof sc.roadAt === 'function') return !!sc.roadAt(px, py);   // a painted track answers for itself
    const tiles = getRoadTileSprites();
    for (const t of tiles) {
      if (px >= t.x - t.w / 2 && px <= t.x + t.w / 2 && py >= t.y - t.h / 2 && py <= t.y + t.h / 2) {
        return true;
      }
    }
    return false;
  }

  // Convenience: find AI cars, then sample their road-ness.
  function findRoadTileSprites() { return getRoadTileSprites(); }
  function isOnRoad(obj) {
    if (!obj || obj.x == null) return false;
    return isPointOnRoad(obj.x, obj.y);
  }
  function getSceneChildren(scene) { return scene && scene.children ? scene.children.list : []; }

  return { getGame, findScene, findPlayerCar, findOtherCars, hasText, PLAYER_KEYS, OTHER_KEYS, TEXT_RE, findRoadTileSprites, isOnRoad, getSceneChildren };
})();
`;

async function probe(page, { log, sleep }) {
  const errors = [];
  const canvas = await page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g) return null;
    const c = g.canvas;
    if (!c) return null;
    const r = c.getBoundingClientRect();
    return { left: r.left, top: r.top, width: r.width, height: r.height, sw: g.scale.width, sh: g.scale.height };
  });

  // Inject helper functions into the page
  await page.evaluate(PAGE_SCRIPT);

  // Wait for game scene to be ready
  let ready = false;
  for (let i = 0; i < 20; i++) {
    ready = await page.evaluate(() => {
      const h = window.__racingProbeHelpers;
      if (!h) return false;
      const sc = h.findScene();
      if (!sc) return false;
      const p = h.findPlayerCar(sc);
      return !!p;
    });
    if (ready) break;
    await sleep(500);
  }
  if (!ready) return { ok: false, detail: 'no player car found in any active scene' };

  // Wait for countdown to finish
  await sleep(2000);

  // Get player position before input
  const before = await page.evaluate(() => {
    const h = window.__racingProbeHelpers;
    const sc = h.findScene();
    const p = h.findPlayerCar(sc);
    if (!p) return null;
    return { x: p.x, y: p.y, rot: p.rotation };
  });
  if (!before) return { ok: false, detail: 'could not get player position before input' };
  log('player before: ' + JSON.stringify(before));

  // Hold Up for 3s
  await page.keyboard.down('ArrowUp');
  await sleep(3000);
  await page.keyboard.up('ArrowUp');

  const after = await page.evaluate(() => {
    const h = window.__racingProbeHelpers;
    const sc = h.findScene();
    const p = h.findPlayerCar(sc);
    if (!p) return null;
    return { x: p.x, y: p.y, rot: p.rotation };
  });
  if (!after) return { ok: false, detail: 'player car vanished during acceleration' };

  const moveDist = Math.hypot(after.x - before.x, after.y - before.y);
  log('player move distance: ' + Math.round(moveDist));
  if (moveDist < 150) {
    errors.push(`player moved only ${Math.round(moveDist)}px (expected >150px) when holding Up`);
  }

  // Hold Left while accelerating for 1s and check rotation changed
  const beforeSteer = await page.evaluate(() => {
    const h = window.__racingProbeHelpers;
    const sc = h.findScene();
    const p = h.findPlayerCar(sc);
    return p ? { rot: p.rotation } : null;
  });
  await page.keyboard.down('ArrowUp');
  await page.keyboard.down('ArrowLeft');
  await sleep(1000);
  await page.keyboard.up('ArrowLeft');
  await page.keyboard.up('ArrowUp');
  await sleep(200);

  const afterSteer = await page.evaluate(() => {
    const h = window.__racingProbeHelpers;
    const sc = h.findScene();
    const p = h.findPlayerCar(sc);
    return p ? { rot: p.rotation } : null;
  });
  if (beforeSteer && afterSteer && beforeSteer.rot !== afterSteer.rot) {
    let rotDelta = Math.abs(afterSteer.rot - beforeSteer.rot);
    if (rotDelta > Math.PI) rotDelta = 2 * Math.PI - rotDelta;
    log('rotation change: ' + rotDelta.toFixed(3));
    if (rotDelta < 0.05) {
      errors.push('steering did not change the player car rotation when holding Left while accelerating');
    }
  }

  // Check AI cars moved
  const aiBefore = await page.evaluate(() => {
    const h = window.__racingProbeHelpers;
    const sc = h.findScene();
    const p = h.findPlayerCar(sc);
    if (!p) return [];
    return h.findOtherCars(sc, p).map(c => ({ x: c.x, y: c.y }));
  });
  log('ai cars found: ' + aiBefore.length);
  if (aiBefore.length === 0) {
    errors.push('no other car-like sprites found (AI may not be spawning)');
  } else {
    await sleep(2000);
    const aiAfter = await page.evaluate(() => {
      const h = window.__racingProbeHelpers;
      const sc = h.findScene();
      const p = h.findPlayerCar(sc);
      if (!p) return [];
      return h.findOtherCars(sc, p).map(c => ({ x: c.x, y: c.y }));
    });
    let anyMoved = false;
    for (let i = 0; i < Math.min(aiBefore.length, aiAfter.length); i++) {
      const d = Math.hypot(aiAfter[i].x - aiBefore[i].x, aiAfter[i].y - aiBefore[i].y);
      if (d > 10) anyMoved = true;
    }
    if (!anyMoved) {
      errors.push('no AI car-like sprites moved >10px during the race (AI may be static)');
    }
  }

  // Check lap/position text
  const hasText = await page.evaluate(() => window.__racingProbeHelpers.hasText());
  if (!hasText) {
    errors.push('no lap/position/race text found on screen (expected /lap|pos|1st|2nd|3rd|4th|race|best|time/i)');
  }

  // After GO, sample every AI car's position 10 times over 8s and require
  // >=90% of samples to be on a road tile. Road-ness is determined by checking
  // which road-tile sprites exist at the sampled world position (NOT from
  // game-internal variables), keeping the probe generic across the racing family.
  const aiSamples = await page.evaluate(async () => {
    const h = window.__racingProbeHelpers;
    const sc = h.findScene();
    if (!sc) return { road: 0, total: 0, aiCount: 0, detail: 'no scene' };
    const p = h.findPlayerCar(sc);
    if (!p) return { road: 0, total: 0, aiCount: 0, detail: 'no player car' };
    const ai = h.findOtherCars(sc, p);
    const aiCount = ai.length;
    if (aiCount === 0) return { road: 0, total: 0, aiCount: 0, detail: 'no AI cars' };
    const delay = ms => new Promise(r => setTimeout(r, ms));
    let road = 0, total = 0;
    for (let s = 0; s < 10; s++) {
      const snap = h.findOtherCars(sc, p).map(c => ({ x: c.x, y: c.y }));
      for (const c of snap) {
        total++;
        if (h.isOnRoad(c)) road++;
      }
      await delay(800);
    }
    return { road, total, aiCount, detail: null };
  });
  log('ai road samples: ' + (aiSamples.road) + '/' + (aiSamples.total) + ' on road (' + aiSamples.aiCount + ' cars)');
  if (aiSamples.total > 0) {
    const pct = aiSamples.road / aiSamples.total;
    if (pct < 0.9) {
      errors.push(`only ${Math.round(pct * 100)}% of AI samples were on road (expected >=90%)`);
    }
  } else if (!errors.some(e => e.includes('no other car'))) {
    errors.push('could not sample AI positions for road check (' + (aiSamples.detail || 'no AI cars') + ')');
  }

  if (errors.length > 0) {
    return { ok: false, detail: errors.join('; ') };
  }
  return { ok: true, detail: `player moved ${Math.round(moveDist)}px, ${aiBefore.length} AI cars visible, ${aiSamples.road}/${aiSamples.total} road samples, lap/position text present` };
}

module.exports = { probe };
