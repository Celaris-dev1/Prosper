// prosper-touch.js: makes Phaser touch targets big enough for a finger. Buttons in a 960-wide game shrink on a phone (a 40 px button is
// about 35 px on a landscape phone), and a thumb needs about 44. Every half second this widens the hit area of each interactive object
// that is smaller than 44 screen px, only into free space: it never grows into a neighbouring interactive object, so rows of choices keep
// their own taps. The picture is unchanged. Dropped into every Phaser build by the pipeline (core/game_system_merger.py).
(function () {
  var MIN = 44;
  function interactive(sc) {
    var out = [];
    (sc.children.list || []).forEach(function (o) {
      if (o.input && o.input.enabled && o.input.hitArea && typeof o.input.hitArea.width === 'number' && typeof o.getBounds === 'function') out.push(o);
    });
    return out;
  }
  function pad() {
    var g = window.game; if (!g || !g.scene || !g.canvas || !g.config) return;
    var k = g.canvas.getBoundingClientRect().width / g.config.width; if (!(k > 0)) return;
    var minG = MIN / k;
    g.scene.getScenes(true).forEach(function (sc) {
      var items = interactive(sc);
      items.forEach(function (o) {
        if (o.__prosperPad === k) return;
        var h = o.input.hitArea, sx = Math.abs(o.scaleX) || 1, sy = Math.abs(o.scaleY) || 1;
        var needW = Math.max(0, minG - h.width * sx), needH = Math.max(0, minG - h.height * sy);
        o.__prosperPad = k;
        if (!needW && !needH) return;
        var b = o.getBounds(), l = needW / 2, r = needW / 2, u = needH / 2, d = needH / 2;
        items.forEach(function (p) {
          if (p === o) return;
          var q = p.getBounds();
          if (q.x < b.right && q.right > b.x) {          // shares columns: limit vertical growth to half the gap
            if (q.y >= b.bottom - 0.5) d = Math.min(d, Math.max(0, (q.y - b.bottom) / 2)); else if (q.bottom <= b.y + 0.5) u = Math.min(u, Math.max(0, (b.y - q.bottom) / 2));
          }
          if (q.y < b.bottom && q.bottom > b.y) {        // shares rows: limit horizontal growth
            if (q.x >= b.right - 0.5) r = Math.min(r, Math.max(0, (q.x - b.right) / 2)); else if (q.right <= b.x + 0.5) l = Math.min(l, Math.max(0, (b.x - q.right) / 2));
          }
        });
        h.x -= l / sx; h.y -= u / sy; h.width += (l + r) / sx; h.height += (u + d) / sy;
      });
    });
  }
  setInterval(function () { try { pad(); } catch (e) { /* never break the game */ } }, 500);
})();
