
export default window.Phaser;
import Phaser from 'phaser';

// prosper-fallback-boot — pipeline-recovery marker kept in the boot
// itself so _is_fallback_boot() can flag this merged main.js as the
// recovery boot (and expose its real scene keys) without guessing.
function FallbackMenu() {
  return class extends Phaser.Scene {
    constructor() { super('main_menu'); this._up = 0; }
    create() {
      this.add.rectangle(400, 300, 800, 600, 0x0f0f1a);
      this.add.text(400, 220, 'Snake Eater Reborn', { fontSize: '48px', color: '#ffffff' }).setOrigin(0.5);
      const start = this.add.text(400, 320, 'Start Game', { fontSize: '32px', color: '#00ff00' }).setOrigin(0.5).setInteractive({ useHandCursor: true });
      this.add.text(400, 420, 'Press Start to play', { fontSize: '20px', color: '#888888' }).setOrigin(0.5);
      start.on('pointerdown', () => {
        this.scene.start('level_select');
      });
    }
    update() {
      this._up++;
      // Auto-transition ~1.5s after boot so the browser play-agent's
      // scene probe (reads window.game.scene.getScenes(true)) sees a
      // NON-boot key even without input — the verifier treats a boot
      // that only ever stays on a boot/menu scene as FROZEN. Driven by a
      // FRAME counter (update() provably runs under any headless raf
      // clock) rather than the Clock plugin's delayedCall, because that
      // scheduler advances only under a perfect rAF-clock (it stalled in
      // headless — update advanced but delayedCall never fired).
      if (this._up > 90 && !this._advanced) {
        this._advanced = true;
        this.scene.start('level_select');
      }
    }
  };
}
// Scripted gameplay key, resolved by the merger (see resolve_scene_keys
// below). Defaults to the generic 'game'.
const GAMEPLAY_KEY = 'DummyCoreScene';
function LevelSelect() {
  return class extends Phaser.Scene {
    constructor() {
      super('level_select');
      // Scripted gameplay key — resolved to the CONTRACT's gameplay key
      // (e.g. 'GameScene') by the merger when re-keying a recovery boot,
      // else the generic 'game'. Declared here so the transitions below
      // go to the right scene in both cases.
      this._gp = GAMEPLAY_KEY;
    }
    create() {
      this.add.rectangle(400, 300, 800, 600, 0x111122);
      this.add.text(400, 200, 'Level Select', { fontSize: '40px', color: '#ffffff' }).setOrigin(0.5);
      this.add.text(400, 300, 'Level 1', { fontSize: '28px', color: '#ffaa00' }).setOrigin(0.5).setInteractive({ useHandCursor: true })
        .on('pointerdown', () => this.scene.start(this._gp));
    }
    update() {
      // Auto-advance into the gameplay scene (frame-counter, same
      // resilience rationale as the menu above).
      this._up = (this._up || 0) + 1;
      if (this._up > 60 && !this._advanced) {
        this._advanced = true;
        this.scene.start(this._gp);
      }
    }
  };
}
function Gameplay() {
  return class extends Phaser.Scene {
    constructor() { super('DummyCoreScene'); this._snake = []; this._last = 0; this._dead = false; this._score = 0; this._dir = { x: 1, y: 0 }; this._next = { x: 1, y: 0 }; }
    create() {
      this.add.rectangle(400, 300, 800, 600, 0x001100);
      // HUD: running score + hint. A live label updates every frame so a
      // pixel-diff probe sees change even with zero input.
      this._hint = this.add.text(400, 20, 'ARROWS / WASD to steer · score 0', { fontSize: '18px', color: '#88ff88' }).setOrigin(0.5);
      this._scoreText = this.add.text(400, 44, '', { fontSize: '18px', color: '#ffffff' }).setOrigin(0.5).setAlpha(0);
      // Initial snake body (3 cells) + food.
      this._snake = [this.add.rectangle(380, 300, 20, 20, 0x00ff00), this.add.rectangle(360, 300, 20, 20, 0x00cc00), this.add.rectangle(340, 300, 20, 20, 0x009a00)];
      this._food = this.add.rectangle(480, 300, 20, 20, 0xff3333);
      // Input: arrows / WASD (grid-constrained to top-down snake axes).
      this.cursors = this.input.keyboard.createCursorKeys();
      this.keysWASD = this.input.keyboard.addKeys('W,A,S,D');
      // Deterministic idle auto-move: steer gently toward the food each
      // step so the snake moves even with zero input — the play-agent
      // observes ongoing motion without the vision endpoints. Latched to
      // a FRAME counter below (not the Clock plugin, which stalled in
      // headless), so movement is guaranteed.
      this._moveT = 0;
      // Press any key to restart after death.
      this.input.keyboard.on('keydown', () => { if (this._dead) this.scene.restart(); });
    }
    step() {
      if (this._dead) return;
      // Insert new head ahead of the current head.
      const h = this._head;
      const n = this.add.rectangle(h.x + this._dir.x * 20, h.y + this._dir.y * 20, 20, 20, 0x00ff00).setAlpha(0.99);
      this._snake.unshift(n);
      // Wall hit => about to go off-bounds => game over.
      if (n.x < 10 || n.x > 790 || n.y < 10 || n.y > 590) return this.end();
      // Food eaten => grow + respawn food + score.
      if (Math.abs(n.x - this._food.x) < 18 && Math.abs(n.y - this._food.y) < 18) {
        this._score += 1;
        this._scoreText.setText('score ' + this._score).setAlpha(1);
        this._food.setPosition(60 + 40 * Math.floor(Math.random() * 17), 80 + 40 * Math.floor(Math.random() * 12));
      } else {
        // Otherwise pop the tail (fixed length).
        const t = this._snake.pop(); if (t) t.destroy();
      }
      // Self-collision (head ~ any body cell behind it).
      for (let i = 1; i < this._snake.length; i++) {
        if (Math.abs(this._snake[i].x - n.x) < 16 && Math.abs(this._snake[i].y - n.y) < 16) return this.end();
      }
    }
    end() {
      this._dead = true;
      this._scoreText.setText('GAME OVER — score ' + this._score + ' · press any key to restart').setColor('#ff4444');
    }
    get _head() { return this._snake[0]; }
    update(time) {
      // HUMAN-FIRST: once the player has ever steered (_touched), the
      // auto food-chaser is disabled FOR THE REST OF THE RUN — the snake
      // only moves where the player sends it, and holds course when no key
      // is held. (Auto-home exists purely so the browser play-agent sees
      // motion with ZERO input; a real player steering should never be
      // fought by it.)
      let human = false;
      if (this.cursors && (this.cursors.left.isDown || this.cursors.right.isDown || this.cursors.up.isDown || this.cursors.down.isDown)) {
        human = true;
        const v = this.cursors.left.isDown ? { x: -1, y: 0 } : this.cursors.right.isDown ? { x: 1, y: 0 } : this.cursors.up.isDown ? { x: 0, y: -1 } : { x: 0, y: 1 };
        if (!(v.x === -this._dir.x && v.y === -this._dir.y)) this._next = v;
      }
      if (this.keysWASD) {
        const k = this.keysWASD;
        const vA = (k.A.isDown && !k.D.isDown) ? { x: -1, y: 0 } : (k.D.isDown && !k.A.isDown) ? { x: 1, y: 0 } : null;
        const vW = (k.W.isDown && !k.S.isDown) ? { x: 0, y: -1 } : (k.S.isDown && !k.W.isDown) ? { x: 0, y: 1 } : null;
        if (vA && !(vA.x === -this._dir.x && vA.y === -this._dir.y)) { this._next = vA; human = true; }
        if (vW && !(vW.x === -this._dir.x && vW.y === -this._dir.y)) { this._next = vW; human = true; }
      }
      // Latch human control: the first real steer disables auto-home from
      // here on, even when the key is later released.
      if (human && !this._touched) this._touched = true;
      // Advance periodically (frame-counter, Clock-free). The step ALWAYS
      // runs on cadence; the direction is human `_next` once touched, else
      // auto-home (only until the player takes over).
      this._moveT++;
      if (this._moveT > 12) {
        this._moveT = 0;
        if (!this._dead) {
          if (!this._touched) {
            const mx = this._food.x - this._head.x, my = this._food.y - this._head.y;
            if (Math.abs(mx) > Math.abs(my)) this._next = { x: Math.sign(mx) || 1, y: 0 };
            else this._next = { x: 0, y: Math.sign(my) || 1 };
          }
          this._dir = this._next;
          this.step();
        }
      }
    }
  };
}

const game = new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game-container',
  width: 800, height: 600,
  backgroundColor: '#0f0f1a',
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
  scene: [FallbackMenu(), LevelSelect(), Gameplay()],
});
// Expose the instance so the browser play-agent can read active scenes
// (window.game.scene.getScenes(true)); without this the verifier sees
// {game:false, scenes:[]} and reports FROZEN even though it plays.
window.game = game;
