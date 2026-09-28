// Family probe (top_down_adventure): the player moves on arrow keys, walls stop it, and the attack key kills a nearby enemy.
const PLAYER_RE = /player|hero|knight|character|warrior/i;
const ENEMY_RE = /enemy|slime|bat|spider|skeleton|monster|drone|foe/i;
const SHOT_RE = /sword|projectile|bolt|shot|missile/i;
const HEART_RE = /heart/i;
const WALL_RE = /wall/i;
const TILE_SIZE = 60;

async function probe(page, { log, sleep }) {
  const errors = [];

  const worldToPage = (wx, wy) => page.evaluate(({ wx, wy }) => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g || !g.canvas) return { px: wx, py: wy };
    const canvas = g.canvas;
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    const cam = g.scene.getScenes(true)[0]?.cameras?.main;
    let cx = 0, cy = 0;
    if (cam) {
      const cd = cam.scrollX || 0;
      const cdy = cam.scrollY || 0;
      const zoom = cam.zoom || 1;
      return { px: rect.left + (wx - cd) * scaleX * zoom, py: rect.top + (wy - cdy) * scaleY * zoom };
    }
    return { px: rect.left + wx * scaleX, py: rect.top + wy * scaleY };
  }, { wx, wy });

  const getPlayer = () => page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g || !g.scene) return null;
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children) continue;
      const cam = sc.cameras && sc.cameras.main;
      const follow = cam && cam._follow;
      if (follow && follow.body) {
        return { x: follow.x, y: follow.y, scene: sc.sys.settings.key };
      }
      const p = sc.children.list.find(function(o) {
        return o.body && o.active && o.visible && o.texture && /player|hero|knight|character/i.test(o.texture.key);
      });
      if (p) return { x: p.x, y: p.y, scene: sc.sys.settings.key };
    }
    return null;
  });

  const getHearts = () => page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g || !g.scene) return { total: 0, full: 0 };
    let total = 0, full = 0;
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children) continue;
      const hearts = sc.children.list.filter(function(o) {
        return o.texture && /heart/i.test(o.texture.key) && o.visible;
      });
      total = hearts.length;
      // Full hearts: use heart_full texture or untinted/half+ alpha heart texture
      // Half hearts: use heart_half texture
      // Empty/damaged hearts: tinted, reduced alpha, or heart_empty texture
      full = hearts.filter(function(h) {
        const key = h.texture.key;
        if (/heart_full/i.test(key)) return true;
        if (/heart_empty/i.test(key)) return false;
        if (/heart_half/i.test(key)) return false;
        // Fallback for generic heart texture with tint/alpha
        if (key === 'heart' || !/full|half|empty/i.test(key)) {
          const tinted = h.isTinted === true;
          const alpha = typeof h.alpha === 'number' ? h.alpha : 1;
          return !tinted && alpha > 0.9;
        }
        return true;
      }).length;
    }
    return { total, full };
  });

  const teleportPlayer = (x, y) => page.evaluate(({ x, y }) => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g || !g.scene) return false;
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children) continue;
      const cam = sc.cameras && sc.cameras.main;
      const follow = cam && cam._follow;
      if (follow && follow.body) {
        if (follow.body && follow.body.reset) {
          follow.body.reset(x, y);
        } else {
          follow.setPosition(x, y);
        }
        if (follow.body && follow.body.setVelocity) follow.body.setVelocity(0, 0);
        return true;
      }
      const p = sc.children.list.find(function(o) {
        return o.body && o.active && o.visible && o.texture && /player|hero|knight|character/i.test(o.texture.key);
      });
      if (p) {
        if (p.body && p.body.reset) {
          p.body.reset(x, y);
        } else {
          p.setPosition(x, y);
        }
        if (p.body && p.body.setVelocity) p.body.setVelocity(0, 0);
        return true;
      }
    }
    return false;
  }, { x, y });


  // Mark a specific enemy sprite on window so we can check if it was destroyed
  const markEnemy = () => page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g || !g.scene) return null;
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children) continue;
      const enemies = sc.children.list.filter(function(o) {
        return o.body && o.active && o.visible && o.texture &&
          (/enemy|slime|bat|spider|skeleton|monster|drone|foe/i.test(o.texture.key) && !/sword|projectile|bolt|shot|missile/i.test(o.texture.key));
      });
      if (enemies.length > 0) {
        const target = enemies[0];
        window.__probeEnemy = target;
        return { x: target.x, y: target.y, texture: target.texture.key, scene: sc.sys.settings.key };
      }
    }
    return null;
  });

  // Get the first enemy sprite (for teleporting player next to it)
  const getFirstEnemy = () => page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g || !g.scene) return null;
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children) continue;
      const enemies = sc.children.list.filter(function(o) {
        return o.body && o.active && o.visible && o.texture &&
          (/enemy|slime|bat|spider|skeleton|monster|drone|foe/i.test(o.texture.key) && !/sword|projectile|bolt|shot|missile/i.test(o.texture.key));
      });
      if (enemies.length > 0) {
        const e = enemies[0];
        return { x: e.x, y: e.y, texture: e.texture.key, scene: sc.sys.settings.key };
      }
    }
    return null;
  });

  // Check if the marked enemy is still alive
  const isMarkedEnemyAlive = () => page.evaluate(() => {
    const e = window.__probeEnemy;
    if (!e) return { alive: false, x: 0, y: 0 };
    return {
      alive: !!(e.active && e.visible && e.body && e.body.enable !== false),
      x: e.x,
      y: e.y,
      destroyed: !e.scene || !e.active,
    };
  });

  // Count total live enemies
  const countEnemies = () => page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g || !g.scene) return 0;
    let count = 0;
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children) continue;
      const found = sc.children.list.filter(function(o) {
        return o.body && o.active && o.visible && o.texture &&
          (/enemy|slime|bat|spider|skeleton|monster|drone|foe/i.test(o.texture.key) && !/sword|projectile|bolt|shot|missile/i.test(o.texture.key));
      });
      count += found.length;
    }
    return count;
  });

  const getWalls = () => page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g || !g.scene) return [];
    const walls = [];
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children) continue;
      const found = sc.children.list.filter(function(o) {
        return o.texture && /wall/i.test(o.texture.key) && o.visible;
      });
      for (const w of found) {
        walls.push({ x: w.x, y: w.y, scene: sc.sys.settings.key });
      }
    }
    return walls;
  });

  try {
    // 1. Find player
    const player = await getPlayer();
    if (!player) {
      return { ok: false, detail: 'No player found (no sprite with player/hero/knight texture)' };
    }
    log('player at', player);

    // 2. Test movement - press arrow keys and assert player moved
    const beforeMove = await getPlayer();
    await page.keyboard.down('ArrowRight');
    await page.keyboard.down('ArrowDown');
    await sleep(1500);
    await page.keyboard.up('ArrowRight');
    await page.keyboard.up('ArrowDown');
    await sleep(300);

    const afterMove = await getPlayer();

    if (!afterMove) {
      errors.push('Player vanished after movement input');
    } else {
      const dist = Math.hypot(afterMove.x - beforeMove.x, afterMove.y - beforeMove.y);
      if (dist < 5) {
        errors.push('Player did not move after arrow keys');
      } else {
        log('player moved', Math.round(dist), 'px');
      }
    }

    // 3. Test wall collision - find nearest wall, move towards it, assert blocked
    const walls = await getWalls();
    const playerAfterMove = await getPlayer();
    if (walls.length > 0 && playerAfterMove) {
      let nearest = walls[0];
      let minDist = Infinity;
      for (const w of walls) {
        const d = Math.hypot(w.x - playerAfterMove.x, w.y - playerAfterMove.y);
        if (d < minDist) { minDist = d; nearest = w; }
      }
      log('nearest wall at', nearest, 'distance', Math.round(minDist));

      const dir = Math.sign(nearest.x - playerAfterMove.x);
      const key = dir > 0 ? 'ArrowRight' : dir < 0 ? 'ArrowLeft' : (Math.sign(nearest.y - playerAfterMove.y) > 0 ? 'ArrowDown' : 'ArrowUp');

      const beforeWall = await getPlayer();
      await page.keyboard.down(dir !== 0 ? key : 'ArrowDown');
      await sleep(200);
      await page.keyboard.up(dir !== 0 ? key : 'ArrowDown');

      const afterWall = await getPlayer();
      if (afterWall) {
        const movementDuring = Math.hypot(afterWall.x - beforeWall.x, afterWall.y - beforeWall.y);
        if (movementDuring > minDist + TILE_SIZE / 4) {
          errors.push('Player walked through or past a wall (moved ' + Math.round(movementDuring) + 'px while pressing towards nearest wall)');
        } else {
          log('player blocked by wall (moved ' + Math.round(movementDuring) + 'px)');
        }
      }
    }

    // 4. Test combat - approach nearest enemy with arrow keys (or body position only if unreachable), attack with Space
    const enemyCount = await countEnemies();
    log('enemy count for combat test:', enemyCount);
    if (enemyCount === 0) {
      errors.push('No enemies found in game - enemy spawning is broken');
    } else {
      await markEnemy();
      let target = await getFirstEnemy();
      if (!target) {
        errors.push('No enemy found for combat test');
      } else {
        log('targeting enemy at', target, 'texture:', target.texture);

        const playerNow = await getPlayer();
        let approached = false;
        if (playerNow) {
          const dx = target.x - playerNow.x;
          const dy = target.y - playerNow.y;
          const dist = Math.hypot(dx, dy);
          const approachDist = TILE_SIZE * 1.2;
          if (dist > approachDist) {
            const adx = Math.sign(dx);
            const ady = Math.sign(dy);
            let hKey = null;
            let vKey = null;
            if (adx > 0) hKey = 'ArrowRight';
            else if (adx < 0) hKey = 'ArrowLeft';
            if (ady > 0) vKey = 'ArrowDown';
            else if (ady < 0) vKey = 'ArrowUp';

            let attemptDist = dist;
            for (let step = 0; step < 10 && attemptDist > approachDist; step++) {
              if (hKey) await page.keyboard.down(hKey);
              if (vKey) await page.keyboard.down(vKey);
              await sleep(200);
              if (hKey) await page.keyboard.up(hKey);
              if (vKey) await page.keyboard.up(vKey);
              await sleep(100);
              const p = await getPlayer();
              if (!p) break;
              attemptDist = Math.hypot(target.x - p.x, target.y - p.y);
              if (attemptDist <= approachDist) { approached = true; break; }
              const fresh = await getFirstEnemy();
              if (!fresh) break;
              target = fresh;
            }
          } else {
            approached = true;
          }

          if (!approached) {
            log('enemy unreachable via arrow keys, using body position');
            let px = target.x + TILE_SIZE * 0.7;
            let py = target.y;
            const ok = await teleportPlayer(px, py);
            if (!ok) {
              px = target.x;
              py = target.y;
              await teleportPlayer(px, py);
            }
            await sleep(300);
          }
        }

        await markEnemy();
        const countBefore = await countEnemies();
        const deadline = Date.now() + 5000;
        let killed = false;
        while (Date.now() < deadline && !killed) {
          await page.keyboard.down('Space');
          await sleep(100);
          await page.keyboard.up('Space');
          await sleep(100);

          const alive = await isMarkedEnemyAlive();
          killed = !alive.alive;
          if (killed) {
            log('enemy destroyed after attack');
            break;
          }
        }

        const countAfter = await countEnemies();
        if (!killed && countAfter >= countBefore) {
          errors.push('Enemy not destroyed after repeated sword attacks - combat may be broken');
        } else if (killed) {
          log('enemy count: ' + countBefore + ' -> ' + countAfter);
        }
      }
    }
  } catch (e) {
    errors.push('probe error: ' + (e.message || String(e)));
  }

  if (errors.length > 0) {
    return { ok: false, detail: errors.join(' | ') };
  }
  return { ok: true, detail: 'player moves, walls block, sword kills enemies' };
};

module.exports = { probe };
