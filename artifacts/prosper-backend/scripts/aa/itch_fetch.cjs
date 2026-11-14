// node itch.cjs <itch page url> <outDir>: take a free itch.io download the way a browser does
const { chromium } = require('playwright');
(async () => {
  const [url, out] = process.argv.slice(2);
  const b = await chromium.launch(); const ctx = await b.newContext({ acceptDownloads: true }); const p = await ctx.newPage();
  await p.goto(url, { waitUntil: 'domcontentloaded' });
  await p.click('a.download_btn, .buy_row a.button, a.buy_btn').catch((e) => console.log('btn', e.message));
  await p.waitForTimeout(3000);
  await p.click('text=No thanks, just take me to the downloads').catch(() => {});
  await p.waitForTimeout(5000); console.log('at', p.url());
  console.log(await p.$$eval('.upload', (us) => us.map((u) => u.innerText.replace(/\s+/g, ' ').slice(0, 80))));
  const btns = await p.$$('.upload .download_btn');
  for (const bt of btns) {
    const d = await Promise.all([p.waitForEvent('download', { timeout: 180000 }), bt.click()]).then((r) => r[0]).catch((e) => console.log('dl', e.message));
    if (d) { const f = out + '/' + d.suggestedFilename(); await d.saveAs(f); console.log('saved', f); }
  }
  await b.close();
})();
