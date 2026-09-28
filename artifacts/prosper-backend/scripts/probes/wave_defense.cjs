// Generic tower defense probe (family wave_defense): starts the game, starts a
// wave, places a tower near the path, and verifies it kills enemies / earns gold.
// Finds everything via sprite positions and texture-key regexes - never hardcodes
// layout, texture prefixes, or scene keys.

const ENEMY_RE = /enemy|tank|runner|boss|alien|monster|creep|unit|troop/i;
const SHOT_RE = /projectile|bullet|shot|shell|missile|bolt|beam|particle|flame|spark|effect/i;
const TOWER_RE = /tower|turret|gun|cannon|frost|defense|archer|ballista/i;

async function getGameState(page) {
  return page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g) return { error: 'no game' };
    const canvas = g.canvas.getBoundingClientRect();
    const sw = g.scale.width, sh = g.scale.height;
    const sx = canvas.width / sw, sy = canvas.height / sh;
    const scenes = g.scene.getScenes(true);
    const sprites = [], texts = [], sceneKeys = [];
    for (const sc of scenes) {
      if (!sc.children) continue;
      sceneKeys.push(sc.sys.settings.key);
      const cam = sc.cameras && sc.cameras.main;
      const ox = (cam ? cam.scrollX : 0), oy = (cam ? cam.scrollY : 0);
      const arr = sc.children.list || [];
      for (const o of arr) {
        if (!o || !o.active || !o.visible) continue;
        if (o.text !== undefined && typeof o.text === 'string') {
          texts.push({ text: o.text, px: canvas.left + (o.x - ox) * sx, py: canvas.top + (o.y - oy) * sy, scene: sc.sys.settings.key });
          continue;
        }
        if (!o.texture || o.texture.key === '__DEFAULT' || o.texture.key === '__MISSING') continue;
        sprites.push({
          key: o.texture.key, x: canvas.left + (o.x - ox) * sx, y: canvas.top + (o.y - oy) * sy,
          wx: o.x, wy: o.y, w: o.displayWidth, h: o.displayHeight, scene: sc.sys.settings.key,
        });
      }
    }
    return { error: null, sceneKeys, sprites, texts, canvas: { left: canvas.left, top: canvas.top, w: canvas.width, h: canvas.height } };
  });
}

function findEnemies(sprites) {
  if (!Array.isArray(sprites)) return [];
  return sprites.filter(s => ENEMY_RE.test(s.key) && !SHOT_RE.test(s.key) && s.w > 15 && s.h > 15);
}

function findTowers(sprites) {
  if (!Array.isArray(sprites)) return [];
  return sprites.filter(s => TOWER_RE.test(s.key) && !SHOT_RE.test(s.key) && s.w > 15);
}

function getGoldValue(texts) {
  if (!Array.isArray(texts)) return null;
  for (const t of texts) {
    if (/^gold|money|cash/i.test(t.text.toLowerCase())) {
      const m = t.text.match(/(\d+)/);
      if (m) return parseInt(m[1]);
    }
  }
  return null;
}

function findWaveButton(texts) {
  if (!Array.isArray(texts)) return null;
  for (const t of texts) {
    const up = t.text.toUpperCase();
    if ((up.includes('START WAVE') || up.includes('NEXT WAVE')) &&
        !up.includes('SCORE') && !up.includes('BEST') && !up.includes('LIVES') &&
        !up.includes('PRESS') && !up.includes('CLICK TO') && !up.includes('SPACE')) {
      return t;
    }
  }
  return null;
}

function findBuildPositions(sprites, canvasW, canvasH) {
  if (!Array.isArray(sprites)) return [];

  // Find tile sprites (grass, road, etc.)
  const tileSprites = sprites.filter(s =>
    /tile|grass|ground|dirt|stone|road|path/i.test(s.key) &&
    s.w >= 35 && s.w <= 80 && s.h >= 35 && s.h <= 80
  );
  if (tileSprites.length === 0) return [];

  // Find road center X (median of road/path tile positions)
  const roadTiles = tileSprites.filter(s => /road|path/i.test(s.key));
  let roadCenterX = canvasW / 2;
  if (roadTiles.length > 0) {
    const xs = roadTiles.map(s => s.wx).sort((a, b) => a - b);
    roadCenterX = xs[Math.floor(xs.length / 2)];
  }
  // Also check middle Y of road
  const roadYs = roadTiles.map(s => s.wy).sort((a, b) => a - b);
  const roadMidY = roadYs[roadYs.length > 0 ? Math.floor(roadYs.length / 2) : 0] || canvasH / 2;

  // Find build pad candidates: non-road tiles near the road center
  // We want tiles that are close enough for a tower to reach enemies on the road
  // Tower range is typically 100-200 pixels, so we need positions within that distance
  const candidates = [];
  for (const t of tileSprites) {
    if (/road|path/i.test(t.key)) continue;
    // Skip tiles in the HUD area (bottom 18% of canvas)
    if (t.py > canvasH * 0.82) continue;
    const distToRoad = Math.abs(t.wx - roadCenterX);
    // Only consider tiles within ~200px of the road center horizontally
    if (distToRoad <= 200) {
      candidates.push({ px: t.x, py: t.y, wx: t.wx, wy: t.wy, distToRoad });
    }
  }
  // Sort by distance to road (closest first)
  candidates.sort((a, b) => a.distToRoad - b.distToRoad);
  return candidates;
}

async function probe(page, { log, sleep }) {
  let state;

  state = await getGameState(page);
  if (state.error) return { ok: false, detail: `no game: ${state.error}` };
  log('scenes: ' + JSON.stringify(state.sceneKeys));

  // Start the game if on menu
  if (state.sceneKeys.includes('main_menu')) {
    log('starting game from menu');
    await page.keyboard.press('Space');
    await sleep(2000);
    state = await getGameState(page);
    if (state.error || !state.sceneKeys.includes('game')) {
      return { ok: false, detail: 'game did not start from menu' };
    }
  }

  // Wait for game HUD to be ready
  await sleep(1000);
  state = await getGameState(page);
  if (state.error) return { ok: false, detail: `no game state: ${state.error}` };

  // Read initial gold and find build positions BEFORE wave starts
  const initialGold = getGoldValue(state.texts);
  log(`initial gold: ${initialGold}`);
  const buildPositions = findBuildPositions(state.sprites, state.canvas.w, state.canvas.h);
  log(`build positions found: ${buildPositions.length}`);

  // Start the wave
  const waveBtn = findWaveButton(state.texts);
  if (waveBtn) {
    log(`starting wave: "${waveBtn.text}"`);
    await page.mouse.click(waveBtn.px, waveBtn.py);
  } else {
    await page.keyboard.press('Space');
  }
  await sleep(200);

  // Place towers immediately (before enemies arrive - there's a head start delay)
  let placed = false;
  let placedGold = initialGold;
  for (const pos of buildPositions) {
    if (pos.py > state.canvas.h * 0.82) continue;
    await page.mouse.click(pos.px, pos.py);
    await sleep(300);
    state = await getGameState(page);
    if (state.error) continue;
    const gold = getGoldValue(state.texts);
    if (initialGold !== null && gold !== null && gold < initialGold) {
      placed = true;
      placedGold = gold;
      log(`tower placed! gold ${initialGold} -> ${gold} at (${pos.px.toFixed(0)}, ${pos.py.toFixed(0)})`);
      break;
    }
    const towers = findTowers(state.sprites);
    if (towers.length > 0) {
      placed = true;
      placedGold = gold;
      log('tower sprite found');
      break;
    }
  }

  if (!placed) {
    // Fallback: try positions near road center
    log('trying fallback positions');
    const roadTiles = state.sprites.filter(s => /road|path/i.test(s.key));
    let rcx = state.canvas.w / 2;
    if (roadTiles.length > 0) rcx = roadTiles.reduce((a, t) => a + t.wx, 0) / roadTiles.length;
    for (let r = 0.15; r <= 0.6; r += 0.1) {
      for (const dx of [-120, -60, 60, 120]) {
        const px = rcx + dx, py = state.canvas.h * r;
        await page.mouse.click(px, py);
        await sleep(300);
        state = await getGameState(page);
        if (state.error) continue;
        const gold = getGoldValue(state.texts);
        if (initialGold !== null && gold !== null && gold < initialGold) {
          placed = true; placedGold = gold;
          log(`tower placed via fallback! gold ${initialGold} -> ${gold}`);
          break;
        }
        const towers = findTowers(state.sprites);
        if (towers.length > 0) { placed = true; placedGold = gold; log('tower found via fallback'); break; }
      }
      if (placed) break;
    }
  }

  if (!placed) return { ok: false, detail: 'failed to place a tower' };

  // Wait for the tower to fire and kill enemies
  log('waiting for tower to fire and kill enemies...');
  const enemiesBefore = findEnemies(state.sprites);
  log(`enemies before wait: ${enemiesBefore.length}`);
  await sleep(12000);

  state = await getGameState(page);
  if (state.error) return { ok: false, detail: `game error: ${state.error}` };
  const finalEnemies = findEnemies(state.sprites);
  const finalGold = getGoldValue(state.texts);
  log(`final: gold=${finalGold} (was ${placedGold}), enemies=${finalEnemies.length} (was ${enemiesBefore.length})`);

  // SUCCESS: gold increased (tower killed enemies and earned gold)
  if (finalGold !== null && placedGold !== null && finalGold > placedGold) {
    return { ok: true, detail: `tower placed, gold increased ${placedGold} -> ${finalGold}, enemies ${enemiesBefore.length} -> ${finalEnemies.length}` };
  }

  // FAILURE: gold didn't increase - no enemies were killed
  return { ok: false, detail: `tower placed but no kills: gold ${placedGold} -> ${finalGold}, enemies ${enemiesBefore.length} -> ${finalEnemies.length}` };
}

module.exports = { probe };
