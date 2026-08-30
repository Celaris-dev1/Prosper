const rand = (min, max) => min + Math.random() * (max - min);
/**
 * Human-behavior emulation before extraction:
 * randomized scroll passes + mouse wiggle. Defeats scroll-depth and
 * interaction-heuristic bot checks.
 */
export async function humanize(page) {
    try {
        // mouse wiggle across the viewport
        const w = 1280;
        const h = 800;
        let x = rand(100, w - 100);
        let y = rand(100, h - 100);
        await page.mouse.move(x, y);
        for (let i = 0; i < 5; i++) {
            x = Math.min(w - 10, Math.max(10, x + rand(-180, 180)));
            y = Math.min(h - 10, Math.max(10, y + rand(-120, 120)));
            await page.mouse.move(x, y, { steps: Math.floor(rand(6, 14)) });
            await page.waitForTimeout(rand(40, 140));
        }
        // randomized scroll passes (down then partial up, like reading)
        await page.evaluate(async () => {
            const total = document.body?.scrollHeight ?? 0;
            if (total <= 0)
                return;
            const step = () => Math.floor(window.innerHeight * (0.3 + Math.random() * 0.4));
            let scrolled = 0;
            const maxScroll = Math.min(total, window.innerHeight * 4);
            while (scrolled < maxScroll) {
                window.scrollBy({ top: step(), behavior: 'instant' });
                scrolled += step();
                await new Promise((r) => setTimeout(r, 80 + Math.random() * 160));
            }
            await new Promise((r) => setTimeout(r, 120 + Math.random() * 200));
            window.scrollBy({ top: -Math.floor(window.innerHeight * 0.5), behavior: 'instant' });
        });
        await page.waitForTimeout(rand(100, 300));
    }
    catch {
        /* navigation closed etc — never fail the scrape for humanization */
    }
}
