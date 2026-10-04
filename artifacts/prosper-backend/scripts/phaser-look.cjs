// phaser-look.cjs: a coarse look signature of a Phaser build in play, for screenshot baselines (conductor/packs/baselines.py).
//
//   NODE_PATH=$(npm root -g) node phaser-look.cjs <baseUrl>
//
// Starts the game the way the gate does (Enter, Space, a click), presses a movement key, and for the frame after the start and the
// frame after input returns the mean luminance on a 16x9 grid (0-255 per cell). Prints one JSON object on the last stdout line:
// { frames: [{ name, sig: [144 ints] }], scene }. Same shape as the three.js gate's frames, so baselines.py compares both.
const { chromium } = require('playwright');
const BASE = process.argv[2];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function grid(page) {
  const png = (await page.screenshot({ type: 'png' })).toString('base64');
  return page.evaluate(async (b64) => {
    const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
    const c = document.createElement('canvas'); c.width = 16; c.height = 9;
    const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0, 16, 9);
    const d = x.getImageData(0, 0, 16, 9).data, out = [];
    for (let i = 0; i < d.length; i += 4) out.push(Math.round(0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]));
    return out;
  }, png);
}

(async () => {
  const browser = await chromium.launch({ ...require('./_chromium.cjs').exe(), headless: true, args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await (await browser.newContext({ viewport: { width: 960, height: 600 } })).newPage();
  await page.goto(BASE + '/index.html');
  await page.waitForFunction(() => window.game && window.game.scene && window.game.scene.getScenes(true).length, null, { timeout: 60000 }).catch(() => null);
  await sleep(1500);
  const keys = () => page.evaluate(() => window.game ? window.game.scene.getScenes(true).map((s) => s.sys.settings.key) : []);
  const inGame = (ks) => ks.some((k) => /^(game|play|level|world|main_game|gameplay)/i.test(k) && !/over|menu|pause|hud|ui/i.test(k));
  for (const k of ['Enter', 'Space', 'Enter']) { if (inGame(await keys())) break; await page.keyboard.press(k); await sleep(900); }
  if (!inGame(await keys())) { await page.mouse.click(480, 350); await sleep(900); }
  await sleep(1500);
  const frames = [{ name: 's_enter', sig: await grid(page) }];
  await page.keyboard.down('ArrowRight'); await page.keyboard.down('Space'); await sleep(900);
  frames.push({ name: 'g1_after_input', sig: await grid(page) });
  await page.keyboard.up('ArrowRight'); await page.keyboard.up('Space');
  console.log(JSON.stringify({ frames, scene: await keys() }));
  await browser.close();
})().catch((e) => { console.log(JSON.stringify({ fatal: String((e && e.message) || e) })); process.exit(0); });
