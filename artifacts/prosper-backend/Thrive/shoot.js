const path = require('path');
const puppeteer = require(path.join(process.cwd(), '..', 'agent', 'node_modules', 'puppeteer'));

(async () => {
  const browser = await puppeteer.launch({
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--window-size=1440,1000'],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 1000, deviceScaleFactor: 1.5 });

  // login via API to grab a session, inject into localStorage
  const res = await fetch('http://127.0.0.1:8765/auth/login', {
    method: 'POST', headers: { 'X-Admin-Token': 'thrive-dev-token' },
  });
  const { token } = await res.json();
  await page.goto('http://127.0.0.1:8765/', { waitUntil: 'networkidle0' });
  await page.evaluate((t) => { localStorage.setItem('thrive_tok', t); }, token);

  // goals view
  await page.goto('http://127.0.0.1:8765/', { waitUntil: 'networkidle0' });
  await page.reload({ waitUntil: 'networkidle0' });
  await new Promise(r => setTimeout(r, 2500));
  await page.screenshot({ path: '/tmp/opencode/ui-goals.png' });

  // approvals view
  await page.evaluate(() => { document.querySelector('[data-t="approvals"]').click(); });
  await new Promise(r => setTimeout(r, 1200));
  await page.screenshot({ path: '/tmp/opencode/ui-approvals.png' });

  await browser.close();
  console.log('screenshots saved');
})();
