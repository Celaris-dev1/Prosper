// Family probe (physics): a slingshot launch must move the projectile >200px
// and disturb the structure (blocks move or get destroyed). Finds matter bodies
// + canvas via window.game alone; matches textures by broad regex.

async function waitForGameScene(page) {
  return page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g) return null;
    const scenes = g.scene.getScenes(true);
    for (const sc of scenes) {
      const world = sc.matter && sc.matter.world;
      if (world && world.localWorld && world.localWorld.bodies && world.localWorld.bodies.length > 0) {
        return { key: sc.sys.settings.key };
      }
    }
    return null;
  });
}

function findProjectile(page, sceneKey) {
  return page.evaluate((sk) => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g) return null;
    const sc = g.scene.getScene(sk);
    if (!sc || !sc.matter || !sc.cameras) return null;
    const cam = sc.cameras.main;
    const bodies = sc.matter.world.localWorld.bodies;
    const projRe = /ball|alien|bird|projectile|stone|rock|egg/i;
    let leftmost = null;
    for (const b of bodies) {
      if (b.isStatic) continue;
      const go = b.gameObject;
      if (!go || !go.active) continue;
      const key = go.texture && go.texture.key ? go.texture.key : '';
      if (projRe.test(key)) {
        if (!leftmost || b.position.x < leftmost.position.x) leftmost = b;
      }
    }
    if (!leftmost) {
      for (const b of bodies) {
        if (b.isStatic) continue;
        const go = b.gameObject;
        if (!go || !go.active) continue;
        if (!leftmost || b.position.x < leftmost.position.x) leftmost = b;
      }
    }
    if (!leftmost || !leftmost.gameObject) return null;
    const go = leftmost.gameObject;
    return {
      wx: leftmost.position.x,
      wy: leftmost.position.y,
      sx: go.x - cam.scrollX,
      sy: go.y - cam.scrollY,
    };
  }, sceneKey);
}

// Returns positions of all non-static dynamic bodies (excluding the projectile)
function snapshotBodies(page, sceneKey, projWx, projWy) {
  return page.evaluate((args) => {
    const { sk, pwx, pwy } = args;
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g) return [];
    const sc = g.scene.getScene(sk);
    if (!sc || !sc.matter) return [];
    const bodies = sc.matter.world.localWorld.bodies;
    const projRe = /ball|alien|bird|projectile|stone|rock|egg/i;
    const result = [];
    for (const b of bodies) {
      if (b.isStatic) continue;
      const go = b.gameObject;
      if (!go || !go.active) continue;
      const key = go.texture && go.texture.key ? go.texture.key : '';
      if (projRe.test(key)) continue; // skip the projectile itself
      const dist = Math.hypot(b.position.x - pwx, b.position.y - pwy);
      if (dist < 5) continue; // skip bodies right at the projectile
      result.push({
        id: go.texture ? go.texture.key : 'unknown',
        x: b.position.x, y: b.position.y,
        speed: b.speed || (b.velocity ? Math.hypot(b.velocity.x, b.velocity.y) : 0),
      });
    }
    return result;
  }, { sk: sceneKey, pwx: projWx, pwy: projWy });
}

function canvasScale(page) {
  return page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g || !g.canvas || !g.scale) return null;
    const c = g.canvas.getBoundingClientRect();
    return { left: c.left, top: c.top, w: c.width, h: c.height, sw: g.scale.width, sh: g.scale.height };
  });
}

function toPage(gs, gx, gy) {
  const sx = (gs.left + gx * gs.w / gs.sw);
  const sy = (gs.top + gy * gs.h / gs.sh);
  return { px: sx, py: sy };
}

async function probe(page, { log, sleep }) {
  // wait for an active scene with matter bodies
  let gi = null;
  for (let i = 0; i < 15; i++) {
    gi = await waitForGameScene(page);
    if (gi) break;
    await sleep(500);
  }
  if (!gi) return { ok: false, detail: 'no active scene with matter bodies found' };

  // give the banner/animation time to finish
  await sleep(1500);

  const proj = await findProjectile(page, gi.key);
  if (!proj) return { ok: false, detail: 'no dynamic body with a projectile-like texture found' };
  log(`launch scene=${gi.key} proj=(${Math.round(proj.wx)},${Math.round(proj.wy)})`);

  const gs = await canvasScale(page);
  if (!gs) return { ok: false, detail: 'could not read canvas scale' };

  // snapshot structure positions before launch
  const before = await snapshotBodies(page, gi.key, proj.wx, proj.wy);
  const beforeCount = before.length;

  // drag back-and-left from the projectile
  const grab = toPage(gs, proj.sx + 30, proj.sy);
  const dragTo = toPage(gs, proj.sx - 140, proj.sy - 30);

  await page.mouse.move(grab.px, grab.py);
  await sleep(80);
  await page.mouse.down();
  await sleep(120);
  await page.mouse.move(dragTo.px, dragTo.py, { steps: 10 });
  await sleep(120);
  await page.mouse.up();
  log('drag released');

  // wait for projectile to move >200px and structure to be disturbed
  let moved = false, hitStructure = false;
  const deadline = Date.now() + 6000;
  while (Date.now() < deadline) {
    await sleep(200);
    const cur = await findProjectile(page, gi.key);
    if (!cur) { break; }
    const d = Math.hypot(cur.wx - proj.wx, cur.wy - proj.wy);
    if (d > 200) { moved = true; }
    if (moved) {
      const after = await snapshotBodies(page, gi.key, cur.wx, cur.wy);
      // structure disturbed if any body has a different position or higher speed,
      // or if the count dropped (destroyed)
      if (after.length < beforeCount) { hitStructure = true; }
      else {
        for (const a of after) {
          const was = before.find(b => b.id === a.id);
          if (!was) { hitStructure = true; break; }
          if (Math.hypot(a.x - was.x, a.y - was.y) > 3 || a.speed > 0.3) {
            hitStructure = true; break;
          }
        }
      }
    }
    if (moved && hitStructure) break;
  }

  const ok = moved && hitStructure;
  const detail = `proj moved>200px=${moved}, structure disturbed=${hitStructure}`;
  log(detail);
  return { ok, detail };
}

module.exports = { probe };
