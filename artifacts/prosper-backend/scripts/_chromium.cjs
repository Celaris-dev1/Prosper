// Which Chromium the gate scripts launch. Playwright wants the exact revision its npm package was built for; a host often has a different,
// pre-installed Chromium (here /opt/pw-browsers/chromium). Any recent Chromium runs these games, so prefer an explicit path over a failed launch
// ("Executable doesn't exist" made every 3D build read as unplayable). PLAYWRIGHT_CHROMIUM_PATH overrides; otherwise Playwright's own default
// is used unless it is missing and a known fallback exists.
const fs = require('fs');
function exe() {
  const p = process.env.PLAYWRIGHT_CHROMIUM_PATH || process.env.CHROMIUM_PATH || '';
  if (p) return { executablePath: p };
  try {
    const own = require('playwright').chromium.executablePath();
    if (own && fs.existsSync(own)) return {};
  } catch (e) { /* fall through to the fallbacks */ }
  for (const c of ['/opt/pw-browsers/chromium', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/google-chrome']) {
    if (fs.existsSync(c)) return { executablePath: c };
  }
  return {};
}
module.exports = { exe };
