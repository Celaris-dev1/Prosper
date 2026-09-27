// Family probe (turn_based): playing a card/piece with real input must change
// a displayed number, and ending the turn must pass it (the hand is redrawn or
// a turn/round counter moves). A card game that renders a hand and reacts to
// clicks can still ignore every play.
async function snapshot(page) {
  return page.evaluate(() => {
    const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
    if (!g) return { error: 'no game' };
    const r = g.canvas.getBoundingClientRect();
    const sx = r.width / g.scale.width, sy = r.height / g.scale.height;
    const H = g.scale.height;
    const texts = [], cards = [], buttons = [];
    for (const sc of g.scene.getScenes(true)) {
      if (!sc.children) continue;
      const cam = sc.cameras && sc.cameras.main;
      const toPage = o => [r.left + (o.x - (cam ? cam.scrollX : 0)) * sx, r.top + (o.y - (cam ? cam.scrollY : 0)) * sy];
      const walk = (list, px, py) => {
        for (const o of list) {
          if (!o.visible || !o.active) continue;
          if (o.list) { walk(o.list, px + o.x, py + o.y); continue; }   // containers
          const ox = o.x + px, oy = o.y + py;
          if (typeof o.text === 'string') {
            texts.push(o.text);
            // a control, not a counter label like "TURN 3" or "HP 4/10"
            if (/end|next|done|turn|pass/i.test(o.text) && !/\d/.test(o.text.replace(/\(\w\)/g, '')))
              buttons.push({ at: toPage({ x: ox, y: oy }), label: o.text });
          } else if (o.input && o.input.enabled && o.texture && o.texture.key !== '__DEFAULT') {
            const k = o.texture.key;
            if (/end|next|done|turn|pass|button/i.test(k)) buttons.push({ at: toPage({ x: ox, y: oy }), label: k });
            else if (/card|tile|piece|chip|token/i.test(k) || oy > H * 0.6) cards.push({ at: toPage({ x: ox, y: oy }), key: k, y: oy });
          }
        }
      };
      walk(sc.children.list, 0, 0);
    }
    const nums = texts.join(' ').match(/\d+/g) || [];
    return { texts, nums: nums.join(','), cards, buttons, hand: cards.map(c => c.key).sort().join('|') };
  });
}

async function probe(page, { log, sleep }) {
  let s0 = null;
  for (let i = 0; i < 8; i++) { s0 = await snapshot(page); if (!s0.error && s0.cards.length) break; await sleep(500); }
  if (!s0 || s0.error) return { ok: false, detail: `no game (${s0 && s0.error})` };
  if (!s0.cards.length) return { ok: false, detail: 'no interactive card/piece objects to play' };
  log(`${s0.cards.length} playable object(s), ${s0.buttons.length} turn control(s)`);
  // play: click each card until a number changes (a card may cost more than we have)
  let played = false;
  for (const c of s0.cards.slice(0, 6)) {
    await page.mouse.click(c.at[0], c.at[1]); await sleep(700);
    let s = await snapshot(page);
    if (s.nums === s0.nums && s0.buttons.length === 0) { /* maybe needs a target: click screen centre */ }
    if (s.nums !== s0.nums) { played = true; log(`played ${c.key}`); break; }
    // click-to-select, click-target games: click the upper middle (enemy/board)
    const vp = page.viewportSize();
    await page.mouse.click(vp.width / 2, vp.height * 0.35); await sleep(700);
    s = await snapshot(page);
    if (s.nums !== s0.nums) { played = true; log(`played ${c.key} on a target`); break; }
  }
  if (!played) {
    for (const k of ['Digit1', 'Enter']) { await page.keyboard.press(k); await sleep(700); }
    const s = await snapshot(page);
    played = s.nums !== s0.nums;
  }
  if (!played) return { ok: false, detail: 'playing cards (click, click+target, key 1) never changed any displayed number' };
  const s1 = await snapshot(page);
  const rank = b => (/end|pass|done/i.test(b.label) ? 0 : 1);
  s1.buttons.sort((a, b) => rank(a) - rank(b));
  if (s1.buttons.length) { const b = s1.buttons[0]; log(`end turn via "${b.label}"`); await page.mouse.click(b.at[0], b.at[1]); }
  else { await page.keyboard.press('KeyE'); await page.keyboard.press('Enter'); }
  let passed = false;
  for (let t = 0; t < 10 && !passed; t++) {
    await sleep(400);
    const s2 = await snapshot(page);
    passed = !s2.error && (s2.hand !== s1.hand || s2.nums !== s1.nums);
  }
  if (!passed) return { ok: false, detail: 'ending the turn changed nothing: no redraw, no counter or HP change' };
  return { ok: true, detail: 'a card play changed the numbers and ending the turn passed it' };
}

module.exports = { probe };
