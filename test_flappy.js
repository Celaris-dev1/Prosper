const { chromium } = require('playwright');

async function testFlappyBird() {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  
  // Listen for console messages and errors
  page.on('console', msg => console.log('CONSOLE:', msg.text()));
  page.on('pageerror', err => console.log('PAGE ERROR:', err.message));
  
  try {
    await page.goto('http://127.0.0.1:8080', { waitUntil: 'networkidle', timeout: 30000 });
    console.log('Page loaded successfully');
    
    // Wait for canvas to appear
    await page.waitForSelector('canvas', { timeout: 10000 });
    console.log('Canvas found');
    
    // Get canvas dimensions
    const canvas = await page.$('canvas');
    const box = await canvas.boundingBox();
    console.log('Canvas size:', box);
    
    // Click to flap - click in the middle of the canvas
    const centerX = box.x + box.width / 2;
    const centerY = box.y + box.height / 2;
    
    // Click multiple times to flap
    for (let i = 0; i < 5; i++) {
      await page.mouse.click(centerX, centerY);
      await page.waitForTimeout(200);
    }
    console.log('Flapped 5 times');
    
    // Wait and check if bird is moving
    await page.waitForTimeout(2000);
    console.log('Test completed - bird should be moving');
    
  } catch (err) {
    console.log('Test error:', err.message);
  }
  
  await browser.close();
}

testFlappyBird().catch(console.error);
