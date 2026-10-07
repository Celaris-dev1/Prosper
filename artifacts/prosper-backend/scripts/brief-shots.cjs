// brief-shots.cjs: take a few screenshots of a finished browser game (Phaser or three.js) for the brief-match check.
//   NODE_PATH=$(npm root -g) node brief-shots.cjs <baseUrl> <outDir>
// Frames: 1_menu (first screen), 2_start (after Enter/Space/click), 3_play (after 5 s of play), 4_play (after 15 s).
const { chromium } = require('playwright');
const [BASE, OUT] = process.argv.slice(2);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch({ ...require('./_chromium.cjs').exe(), headless: true,
    args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox', '--autoplay-policy=no-user-gesture-required'] });
  const page = await (await browser.newContext({ viewport: { width: 960, height: 600 } })).newPage();
  const errs = []; page.on('pageerror', (e) => errs.push(String(e).slice(0, 140)));
  await page.goto(BASE + '/index.html');
  await sleep(6000);
  await page.screenshot({ path: OUT + '/1_menu.png' });
  for (const k of ['Enter', 'Space', 'Enter']) { await page.keyboard.press(k); await sleep(800); }
  await page.mouse.click(480, 380); await sleep(1500);
  await page.screenshot({ path: OUT + '/2_start.png' });
  const pad = ['ArrowUp', 'ArrowRight', 'ArrowLeft', 'Space', 'KeyW', 'KeyA', 'KeyD', 'KeyS'];
  const act = async (ms) => { const t = Date.now(); while (Date.now() - t < ms) { const k = pad[Math.floor(Math.random() * pad.length)];
    await page.keyboard.down(k); await sleep(250); await page.keyboard.up(k); } };
  await act(5000); await page.screenshot({ path: OUT + '/3_play.png' });
  await act(10000); await page.screenshot({ path: OUT + '/4_play.png' });
  console.log(JSON.stringify({ errors: errs.slice(0, 3) }));
  await browser.close();
})().catch((e) => { console.log('FAIL ' + e); process.exit(1); });
