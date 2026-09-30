import Phaser from 'phaser';

/**
 * StatBars: player HP bar, block shield badge, energy orb, and enemy HP bar.
 * All values are clamped and rendered with real manifest textures
 * ('player_health' chip as HP bar, 'player_energy' chip as the energy orb).
 */
export class StatBars {
  private scene: Phaser.Scene;

  private playerHpBar!: Phaser.GameObjects.Image;
  private playerHpText!: Phaser.GameObjects.Text;
  private blockIcon!: Phaser.GameObjects.Image;
  private blockText!: Phaser.GameObjects.Text;
  private energyOrb!: Phaser.GameObjects.Image;
  private energyText!: Phaser.GameObjects.Text;
  private enemyHpBar!: Phaser.GameObjects.Image;
  private enemyHpText!: Phaser.GameObjects.Text;

  private playerMaxHp = 1;
  private enemyMaxHp = 1;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  build(width: number, height: number): void {
    const style: Phaser.Types.GameObjects.Text.TextStyle = {
      fontFamily: 'Arial Black, Arial, sans-serif',
      fontSize: '16px',
      color: '#e8d8c4',
      stroke: '#1a1208',
      strokeThickness: 4,
    };

    // Player HP bar (bottom-left area, above the hand)
    const hpX = 90;
    const hpY = height - 150;
    this.playerHpBar = this.scene.add
      .image(hpX, hpY, 'player_health')
      .setOrigin(0, 0.5)
      .setScale(2.4, 0.6)
      .setDepth(30);
    this.playerHpText = this.scene.add
      .text(hpX + 4, hpY, '0/0', style)
      .setOrigin(0, 0.5)
      .setDepth(31);

    // Block shield badge, right of HP bar
    this.blockIcon = this.scene.add
      .image(hpX + 190, hpY, 'intent_block')
      .setScale(0.45)
      .setDepth(30)
      .setAlpha(0);
    this.blockText = this.scene.add
      .text(hpX + 190, hpY, '0', { ...style, color: '#9fd8ff' })
      .setOrigin(0.5)
      .setDepth(31)
      .setAlpha(0);

    // Energy orb (bottom-right corner)
    const orbX = width - 60;
    const orbY = height - 140;
    this.energyOrb = this.scene.add
      .image(orbX, orbY, 'player_energy')
      .setScale(1.4)
      .setDepth(30);
    this.energyText = this.scene.add
      .text(orbX, orbY, '0/0', { ...style, color: '#7fd8ff', fontSize: '18px' })
      .setOrigin(0.5)
      .setDepth(31);
  }

  /** Position of the enemy HP bar anchor, so callers can align other elements. */
  setEnemyBarPosition(x: number, y: number): void {
    this.enemyHpBar.setPosition(x, y);
    this.enemyHpText.setPosition(x, y + 24);
  }

  /** Creates the enemy HP bar at the given location (call after build). */
  buildEnemyBar(x: number, y: number): void {
    this.enemyHpBar = this.scene.add
      .image(x, y, 'player_health')
      .setOrigin(0.5)
      .setScale(3.0, 0.5)
      .setDepth(16)
      .setTint(0xff8888);
    this.enemyHpText = this.scene.add
      .text(x, y + 24, '0/0', {
        fontFamily: 'Arial Black, Arial, sans-serif',
        fontSize: '16px',
        color: '#ff8a8a',
        stroke: '#1a0808',
        strokeThickness: 4,
      })
      .setOrigin(0.5)
      .setDepth(30);
  }

  setPlayerHp(current: number, max: number): void {
    const cur = Phaser.Math.Clamp(Math.floor(current), 0, Math.max(1, Math.floor(max)));
    this.playerMaxHp = Math.max(1, Math.floor(max));
    this.playerHpText.setText(`${cur}/${this.playerMaxHp}`);
    const ratio = cur / this.playerMaxHp;
    // Shrink the bar horizontally to represent remaining health.
    this.playerHpBar.setScale(2.4 * ratio, 0.6);
    this.playerHpBar.setTint(ratio > 0.5 ? 0xffffff : ratio > 0.25 ? 0xffcc66 : 0xff5555);
  }

  setBlock(block: number): void {
    const b = Math.max(0, Math.floor(block));
    const show = b > 0;
    this.blockIcon.setAlpha(show ? 1 : 0);
    this.blockText.setAlpha(show ? 1 : 0);
    this.blockText.setText(String(b));
    if (show) {
      this.scene.tweens.add({
        targets: [this.blockIcon, this.blockText],
        scale: { from: show ? 1.15 : 0.45, to: show ? 1 : 0.45 },
        duration: 150,
        ease: 'Back.easeOut',
      });
    }
  }

  setEnergy(current: number, max: number): void {
    const cur = Phaser.Math.Clamp(Math.floor(current), 0, Math.max(0, Math.floor(max)));
    const mx = Math.max(0, Math.floor(max));
    this.energyText.setText(`${cur}/${mx}`);
    this.energyOrb.setTint(cur > 0 ? 0xffffff : 0x555555);
    if (cur === 0) {
      this.scene.tweens.add({
        targets: this.energyOrb,
        alpha: { from: 0.6, to: 1 },
        duration: 400,
        yoyo: true,
      });
    }
  }

  setEnemyHp(current: number, max: number): void {
    const cur = Phaser.Math.Clamp(Math.floor(current), 0, Math.max(1, Math.floor(max)));
    this.enemyMaxHp = Math.max(1, Math.floor(max));
    this.enemyHpText.setText(`${cur}/${this.enemyMaxHp}`);
    const ratio = cur / this.enemyMaxHp;
    this.enemyHpBar.setScale(3.0 * ratio, 0.5);
  }

  flashEnemyHit(): void {
    this.scene.tweens.add({
      targets: this.enemyHpBar,
      alpha: { from: 0.3, to: 1 },
      duration: 120,
      yoyo: true,
    });
  }
}