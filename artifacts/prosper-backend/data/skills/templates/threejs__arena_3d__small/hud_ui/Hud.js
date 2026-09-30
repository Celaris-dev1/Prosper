// DOM overlay: menu, in-game HUD, game-over. Text is real DOM so screen readers and the gate can see it.
const css = `
#hud::before{content:'';position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at center,transparent 55%,rgba(2,3,12,.55) 100%)}
#hud{position:fixed;inset:0;pointer-events:none;font-family:'Segoe UI',system-ui,sans-serif;color:#e8f1ff}
#hud .bar{position:absolute;top:14px;left:16px;right:16px;display:flex;justify-content:space-between;font-weight:700;letter-spacing:.08em;text-shadow:0 0 8px #2b6bff}
#hud .hp{width:min(260px,40vw);height:12px;border:1px solid #35e0ff;border-radius:7px;overflow:hidden;background:#0a1030}
#hud .hp i{display:block;height:100%;background:linear-gradient(90deg,#ff3a5c,#35e0ff);width:100%}
#hud .panel{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;background:radial-gradient(ellipse at center,#0a1240cc,#02030acc);pointer-events:auto;text-align:center}
#hud h1{font-size:clamp(28px,7vw,64px);margin:0 0 6px;letter-spacing:.3em;color:#35e0ff;text-shadow:0 0 24px #35e0ff}
#hud p{margin:6px 0;opacity:.9} #hud button{margin-top:16px;padding:12px 34px;font:700 18px inherit;letter-spacing:.2em;color:#02030a;background:#35e0ff;border:0;border-radius:6px;cursor:pointer;box-shadow:0 0 22px #35e0ff}
#hud button.alt{margin-left:12px;background:#ff2e9a;box-shadow:0 0 22px #ff2e9a}
#hud .hidden{display:none}`;

export class Hud {
  constructor(onStart, onOnline) {
    const style = document.createElement('style'); style.textContent = css; document.head.appendChild(style);
    this.root = document.createElement('div'); this.root.id = 'hud';
    this.root.innerHTML = `
      <div class="bar hidden" id="bar"><span id="score">SCORE 0</span><span class="hp"><i id="hp"></i></span><span id="wave">WAVE 1</span></div>
      <div class="panel" id="menu"><h1>ION ARENA</h1><p>Survive the drone waves.</p><p>WASD move &nbsp; E jump &nbsp; Space / click fire</p><button id="play">PLAY</button><button id="online" class="alt">PLAY ONLINE</button><p id="status">press Enter or click PLAY</p></div>
      <div class="panel hidden" id="over"><h1 id="overTitle">GAME OVER</h1><p id="overScore"></p><button id="again">PLAY AGAIN</button><p>press Enter</p></div>`;
    document.body.appendChild(this.root);
    const $ = (id) => this.root.querySelector('#' + id);
    this.el = { bar: $('bar'), menu: $('menu'), over: $('over'), score: $('score'), hp: $('hp'), wave: $('wave'), title: $('overTitle'), os: $('overScore') };
    $('play').addEventListener('click', onStart); $('again').addEventListener('click', onStart);
    $('online').addEventListener('click', () => onOnline && onOnline());
    this.status = $('status');
    this.onStart = onStart;
  }
  setStatus(t) { this.status.textContent = t; }
  showMenu() { this.el.menu.classList.remove('hidden'); this.el.over.classList.add('hidden'); this.el.bar.classList.add('hidden'); }
  showPlaying() { this.el.menu.classList.add('hidden'); this.el.over.classList.add('hidden'); this.el.bar.classList.remove('hidden'); }
  showOver(score, wave, won) {
    this.el.title.textContent = won ? 'ARENA CLEARED' : 'GAME OVER';
    this.el.os.textContent = `Score ${score} — reached wave ${wave}`;
    this.el.over.classList.remove('hidden'); this.el.bar.classList.add('hidden');
  }
  update(score, health, wave) {
    this.el.score.textContent = 'SCORE ' + score; this.el.wave.textContent = 'WAVE ' + wave;
    this.el.hp.style.width = Math.max(0, health) + '%';
  }
}
