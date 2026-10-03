// prosper-rotate.js: a landscape Phaser game on a phone held upright is shrunk to a thumbnail (a 960-wide canvas on a 390-wide screen is
// drawn at 40%, so its text is about 6 px high). This asks the player to turn the phone, and lets them play anyway. Dropped into every
// Phaser build by the pipeline (core/game_system_merger.py); it does nothing on desktops, in landscape, or for portrait games.
(function () {
  var portrait = window.matchMedia('(orientation: portrait) and (max-width: 600px)');
  var box = null, dismissed = false, tries = 0;
  function landscapeGame() { var g = window.game; return !!(g && g.config && +g.config.width > +g.config.height); }
  function build() {
    box = document.createElement('div');
    box.setAttribute('data-prosper', 'rotate-hint');
    box.style.cssText = 'position:fixed;inset:0;z-index:2147483000;background:rgba(0,0,0,.9);color:#fff;display:none;flex-direction:column;align-items:center;justify-content:center;gap:18px;font:600 18px/1.4 system-ui,sans-serif;text-align:center;padding:24px';
    var t = document.createElement('div'); t.textContent = 'Turn your phone sideways for the best view';
    var b = document.createElement('button'); b.type = 'button'; b.textContent = 'Play anyway';
    b.style.cssText = 'min-width:160px;min-height:48px;font:600 16px system-ui,sans-serif;border:0;border-radius:24px;background:#ffd166;color:#111';
    b.addEventListener('click', function () { dismissed = true; sync(); });
    b.addEventListener('touchend', function (e) { e.preventDefault(); dismissed = true; sync(); });
    box.appendChild(t); box.appendChild(b); document.body.appendChild(box);
  }
  function sync() { if (!box) build(); box.style.display = (portrait.matches && !dismissed && landscapeGame()) ? 'flex' : 'none'; }
  function start() {
    sync();
    if (!landscapeGame() && tries++ < 40) setTimeout(start, 500);        // the game object appears a moment after load
  }
  if (portrait.addEventListener) portrait.addEventListener('change', function () { dismissed = false; sync(); });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
