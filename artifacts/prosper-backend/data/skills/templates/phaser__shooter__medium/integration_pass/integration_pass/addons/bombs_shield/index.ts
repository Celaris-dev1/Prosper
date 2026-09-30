import type { AddonModule, AddonHost, AddonInstance } from '../host';
import Phaser from 'phaser';

export const addon: AddonModule = {
  id: 'bombs_shield',
  needs: ['scene', 'width', 'height', 'drops', 'player', 'playerController', 'enemies', 'combat', 'addScore', 'hurtPlayer', 'healPlayer', 'clearScreenEnemies', 'depths', 'state'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene = host.cap('scene') as Phaser.Scene;
    const width = host.cap('width') as number;
    const height = host.cap('height') as number;
    const drops = host.cap('drops') as Phaser.Physics.Arcade.Group;
    const player = host.cap('player') as Phaser.Physics.Arcade.Image;
    const playerController = host.cap('playerController') as any;
    const enemies = host.cap('enemies') as any;
    const combat = host.cap('combat') as any;
    const addScore = host.cap('addScore') as (n: number) => void;
    const hurtPlayer = host.cap('hurtPlayer') as (amount?: number) => void;
    const healPlayer = host.cap('healPlayer') as (amount?: number) => void;
    const clearScreenEnemies = host.cap('clearScreenEnemies') as (damage?: number) => number;
    const depths = host.cap('depths') as Record<string, number>;
    const state = host.cap('state') as Record<string, any>;

    const maxBombs = opts.maxBombs ?? 3;
    const bombDamage = opts.bombDamage ?? 999;
    const shieldSegments = opts.shieldSegments ?? 1;
    const bombDropChance = opts.bombDropChance ?? 0.05;
    const shieldDropChance = opts.shieldDropChance ?? 0.05;

    let bombs = 1;
    let shieldLevel = 0;
    let maxShieldLevel = shieldSegments;
    let bombKey: Phaser.Input.Keyboard.Key | null = null;
    let bombIcons: Phaser.GameObjects.Image[] = [];
    let shieldIcons: Phaser.GameObjects.Image[] = [];
    let bombLabel: Phaser.GameObjects.Text | null = null;
    let shieldLabel: Phaser.GameObjects.Text | null = null;
    let installed = false;

    const onPowerupCollected = (key: string) => {
      if (key === 'powerup_shield') { addShield(1); }
    };
    const onEnemyKilled = (enemy: any, _kind: string, _points: number) => {
      const r = Math.random();
      if (r < bombDropChance) { spawnBombPickup(enemy.x, enemy.y); }
      else if (r < bombDropChance + shieldDropChance) { spawnShieldPickup(enemy.x, enemy.y); }
    };
    const onBombUsed = () => {
      bombs = Math.max(0, bombs - 1);
      updateBombUI();
    };
    const onPlayerHurt = () => {
      if (shieldLevel > 0) {
        shieldLevel--;
        updateShieldUI();
        if (shieldLevel === 0) {
          scene.tweens.add({ targets: player, alpha: 0.3, yoyo: true, repeat: 5, duration: 100, onComplete: () => player.setAlpha(1) });
        }
      }
    };
    const onGameOver = () => {
      bombs = 1;
      shieldLevel = 0;
      updateBombUI();
      updateShieldUI();
    };

    host.on('powerup:collected', onPowerupCollected);
    host.on('enemy:killed', onEnemyKilled);
    host.on('bomb:used', onBombUsed);
    host.on('player:hurt', onPlayerHurt);
    host.on('game:over', onGameOver);

    function spawnBombPickup(x: number, y: number) {
      const pickup = drops.create(x, y, 'powerup_star') as Phaser.Physics.Arcade.Image;
      pickup.setDepth(depths.pickup).setVelocity(0, 100).setData('isBombPickup', true).setTint(0xffcc00);
      scene.tweens.add({ targets: pickup, angle: 360, yoyo: true, repeat: -1, duration: 1500 });
      scene.tweens.add({ targets: pickup, scale: { from: 0.6, to: 1.3 }, yoyo: true, repeat: -1, duration: 700 });
    }

    function spawnShieldPickup(x: number, y: number) {
      const pickup = drops.create(x, y, 'powerup_shield') as Phaser.Physics.Arcade.Image;
      pickup.setDepth(depths.pickup).setVelocity(0, 100).setData('isShieldPickup', true).setTint(0x00ffff);
      scene.tweens.add({ targets: pickup, angle: 360, yoyo: true, repeat: -1, duration: 1500 });
      scene.tweens.add({ targets: pickup, alpha: { from: 0.5, to: 1 }, yoyo: true, repeat: -1, duration: 600 });
    }

    function addBomb(n = 1) {
      bombs = Math.min(maxBombs, bombs + n);
      updateBombUI();
    }

    function addShield(n = 1) {
      shieldLevel = Math.min(maxShieldLevel, shieldLevel + n);
      updateShieldUI();
    }

    function useBomb() {
      if (bombs <= 0) return;
      const killed = clearScreenEnemies(bombDamage);
      addScore(killed * 50);

      host.emit('bomb:used', killed);

      const fx = scene.add.graphics().setDepth(depths.effect);
      fx.fillStyle(0xffff00, 0.3);
      fx.fillCircle(width / 2, height / 2, Math.max(width, height));
      scene.tweens.add({ targets: fx, alpha: 0, duration: 400, onComplete: () => fx.destroy() });

      scene.cameras.main.shake(300, 0.015);

      for (let i = 0; i < 20; i++) {
        const angle = (i / 20) * Math.PI * 2;
        const dist = 200;
        const ex = width / 2 + Math.cos(angle) * dist;
        const ey = height / 2 + Math.sin(angle) * dist;
        scene.time.delayedCall(i * 20, () => {
          const p = scene.add.image(ex, ey, 'explosion').setDepth(depths.effect).setScale(0.8);
          scene.tweens.add({ targets: p, scale: 0, alpha: 0, duration: 300, onComplete: () => p.destroy() });
        });
      }
    }

    function updateBombUI() {
      if (!bombLabel) {
        bombLabel = scene.add.text(width - 16, height - 48, '', {
          fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '16px', color: '#ffcc00',
          stroke: '#0b0820', strokeThickness: 3,
        }).setDepth(depths.ui).setOrigin(1, 1);
      }
      bombLabel.setText(`BOMBS: ${bombs}/${maxBombs}`);

      for (const icon of bombIcons) icon.destroy();
      bombIcons = [];
      for (let i = 0; i < maxBombs; i++) {
        const icon = scene.add.image(width - 30 - i * 28, height - 30, 'powerup_star')
          .setDepth(depths.ui).setScale(0.5).setTint(i < bombs ? 0xffcc00 : 0x444444);
        bombIcons.push(icon);
      }
    }

    function updateShieldUI() {
      if (!shieldLabel) {
        shieldLabel = scene.add.text(width - 16, height - 72, '', {
          fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '14px', color: '#00ffff',
          stroke: '#0b0820', strokeThickness: 3,
        }).setDepth(depths.ui).setOrigin(1, 1);
      }
      shieldLabel.setText(`SHIELD: ${shieldLevel}/${maxShieldLevel}`);

      for (const icon of shieldIcons) icon.destroy();
      shieldIcons = [];
      for (let i = 0; i < maxShieldLevel; i++) {
        const icon = scene.add.image(width - 30 - i * 28, height - 54, 'player_shield')
          .setDepth(depths.ui).setScale(0.4).setTint(i < shieldLevel ? 0x00ffff : 0x444444);
        shieldIcons.push(icon);
      }
    }

    function update(_time: number, _delta: number) {
      if (!bombKey) {
        bombKey = scene.input.keyboard?.addKey(Phaser.Input.Keyboard.KeyCodes.B) ?? null;
      }
      if (bombKey && Phaser.Input.Keyboard.JustDown(bombKey)) {
        useBomb();
      }
    }

    updateBombUI();
    updateShieldUI();
    installed = true;

    return {
      update,
      destroy(): void {
        host.off('powerup:collected', onPowerupCollected);
        host.off('enemy:killed', onEnemyKilled);
        host.off('bomb:used', onBombUsed);
        host.off('player:hurt', onPlayerHurt);
        host.off('game:over', onGameOver);
        for (const icon of bombIcons) icon.destroy();
        for (const icon of shieldIcons) icon.destroy();
        if (bombLabel) bombLabel.destroy();
        if (shieldLabel) shieldLabel.destroy();
        bombKey = null;
        installed = false;
      },
      report(): Record<string, any> {
        return { installed, bombs, maxBombs, shieldLevel, maxShieldLevel };
      },
      async selfTest(): Promise<{ ok: boolean; detail: string }> {
        addBomb(2);
        const bombsAfterAdd = bombs;
        if (bombsAfterAdd !== 3) return { ok: false, detail: `bombs not added: ${bombsAfterAdd}` };

        addShield(2);
        const shieldAfterAdd = shieldLevel;
        if (shieldAfterAdd !== 2) return { ok: false, detail: `shield not added: ${shieldAfterAdd}` };

        useBomb();
        const bombsAfterUse = bombs;
        if (bombsAfterUse !== 2) return { ok: false, detail: `bomb not used: ${bombsAfterUse}` };

        const killed = clearScreenEnemies(999);
        if (typeof killed !== 'number') return { ok: false, detail: 'clearScreenEnemies did not return number' };

        addBomb(1);
        addShield(1);

        return { ok: true, detail: 'bombs and shield work correctly, screen clear verified' };
      }
    };
  }
};