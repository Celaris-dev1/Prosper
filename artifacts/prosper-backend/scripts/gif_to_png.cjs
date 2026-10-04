// gif_to_png.cjs — write <name>.png (first frame) next to each .gif given on the command line.
// Godot 4 has no GIF loader, and ffmpeg is not installed here; headless Chromium decodes GIFs.
//   NODE_PATH=$(npm root -g) node gif_to_png.cjs a.gif b.gif ...
const fs = require('fs');
const { chromium } = require('playwright');
(async () => {
  const files = process.argv.slice(2);
  if (!files.length) return;
  const browser = await chromium.launch({ ...require('./_chromium.cjs').exe(), headless: true });
  const page = await browser.newPage();
  let done = 0;
  for (const f of files) {
    try {
      const b64 = fs.readFileSync(f).toString('base64');
      const png = await page.evaluate(async (data) => {
        const img = new Image();
        img.src = 'data:image/gif;base64,' + data;
        await img.decode();
        const c = document.createElement('canvas');
        c.width = img.naturalWidth; c.height = img.naturalHeight;
        c.getContext('2d').drawImage(img, 0, 0);
        return c.toDataURL('image/png').split(',')[1];
      }, b64);
      fs.writeFileSync(f.replace(/\.gif$/i, '.png'), Buffer.from(png, 'base64'));
      done++;
    } catch (e) { /* leave this one; the play gate will name it */ }
  }
  console.log(JSON.stringify({ converted: done, total: files.length }));
  await browser.close();
})();
