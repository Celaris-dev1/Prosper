import Phaser from 'phaser';

export type BlockMaterial = 'wood' | 'stone' | 'glass';
export type EnemyType = 'alien';

export type PieceType = 'square' | 'plank' | 'plank_large' | 'post';

export interface BlockDef {
  x: number;
  y: number;
  piece: PieceType;
  material: BlockMaterial;
  angle?: number;
}

export interface EnemyDef {
  x: number;
  y: number;
  type: EnemyType;
  variant?: 'green' | 'pink' | 'beige' | 'blue';
}

export interface LevelDef {
  blocks: BlockDef[];
  enemies: EnemyDef[];
}

interface BlockState {
  gameObject: Phaser.Types.Physics.Matter.Image;
  material: BlockMaterial;
  piece: PieceType;
  damage: number;
  threshold: number;
}

const BLOCK_THRESHOLD: Record<BlockMaterial, number> = { wood: 2, stone: 3, glass: 1 };
const GROUND_Y = 540 - 120;

const PIECE_SCALES: Record<PieceType, number> = {
  square: 0.8,
  plank: 0.5,
  plank_large: 0.5,
  post: 0.4,
};

type PieceDims = { w: number; h: number };
const PIECE_BODY: Record<PieceType, PieceDims> = {
  square: { w: 56, h: 56 },
  plank: { w: 110, h: 28 },
  plank_large: { w: 110, h: 28 },
  post: { w: 28, h: 110 },
};

const ENEMY_SCALE = 0.8;
const ENEMY_BODY_RADIUS = 28;

export class StructureSystem {
  readonly scene: Phaser.Scene;
  private levels: LevelDef[] = [];
  private blocks: Map<Phaser.Types.Physics.Matter.Image, BlockState> = new Map();
  private enemies: Phaser.Types.Physics.Matter.Image[] = [];
  private _levelIndex = 0;
  private disposed = false;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  setLevels(levels: LevelDef[]) {
    this.levels = levels;
  }

  get levelIndex(): number { return this._levelIndex; }
  set levelIndex(v: number) { this._levelIndex = v; }
  get totalLevels(): number { return this.levels.length; }

  buildLevel() {
    if (this.disposed) return;
    const level = this.levels[this._levelIndex];
    if (!level) return;
    this.buildBlocks(level.blocks);
    this.buildEnemies(level.enemies);
  }

   private pieceTexture(piece: PieceType, material: BlockMaterial, damaged: boolean): string {
    const suffix = damaged ? '_damaged' : '';
    if (piece === 'plank_large') {
      const key = `${material}_plank_large${suffix}`;
      if (this.scene.textures.exists(key)) return key;
    }
    if (piece === 'plank') {
      const key = `${material}_plank_med${suffix}`;
      if (this.scene.textures.exists(key)) return key;
    }
    const base = `${material}_${piece}`;
    const key2 = damaged ? `${base}_damaged` : base;
    if (this.scene.textures.exists(key2)) return key2;
    return base;
  }

  private buildBlocks(blocks: BlockDef[]) {
    if (this.disposed || !this.scene.matter) return;
    for (const b of blocks) {
      const texture = this.pieceTexture(b.piece, b.material, false);
      const dims = PIECE_BODY[b.piece];
      const scale = PIECE_SCALES[b.piece];
      const img = this.scene.matter.add.image(b.x, b.y, texture) as Phaser.Types.Physics.Matter.Image;
      if (!img || !img.body) continue;
      img.body.restitution = 0.2;
      img.body.friction = 0.01;
      img.body.frictionAir = 0.001;
       img.body.label = 'block';
      img.setScale(scale);
      img.setDepth(8);
      if (b.angle) {
        img.setAngle(b.angle);
      }
      const state: BlockState = {
        gameObject: img,
        material: b.material,
        piece: b.piece,
        damage: 0,
        threshold: BLOCK_THRESHOLD[b.material],
      };
      this.blocks.set(img, state);
      img.setData('blockState', state);
    }
  }

  private buildEnemies(enemies: EnemyDef[]) {
    if (this.disposed || !this.scene.matter) return;
    for (const e of enemies) {
      const variant = e.variant || 'green';
      const textureKey = `enemy_${variant}`;
      const img = this.scene.matter.add.image(e.x, e.y, textureKey) as Phaser.Types.Physics.Matter.Image;
      if (!img || !img.body) continue;
      img.body.restitution = 0.3;
      img.body.friction = 0.01;
      img.body.frictionAir = 0.03;
      img.body.label = 'enemy';
      img.setScale(ENEMY_SCALE);
      img.setDepth(9);
      (Phaser.Physics.Matter as any).Matter.Body.setInertia(img.body, Infinity);
      img.setData('isEnemy', true);
      this.enemies.push(img);
    }
  }

  damageBlock(gameObject: Phaser.Types.Physics.Matter.Image, impulse: number) {
    if (this.disposed) return false;
    const state = this.blocks.get(gameObject);
    if (!state) return false;
    const impact = Math.abs(impulse);
    if (impact > 0.5) { state.damage += 1; }
    if (impact > 1.5) { state.damage += 1; }
    if (state.damage >= state.threshold) {
      const damagedKey = this.pieceTexture(state.piece, state.material, true);
      if (gameObject.texture.key !== damagedKey && this.scene.textures.exists(damagedKey)) {
        gameObject.setTexture(damagedKey);
      }
      state.damage += 1;
      if (state.damage >= state.threshold + 2) {
        this.destroyBlock(gameObject, state);
        return true;
      }
      return false;
    }
    return false;
  }

  destroyBlock(gameObject: Phaser.Types.Physics.Matter.Image, state?: BlockState) {
    if (this.disposed || !this.blocks.has(gameObject)) return;
    const st = state || this.blocks.get(gameObject);
    this.blocks.delete(gameObject);
    const { x, y } = gameObject;
    this.spawnDebris(st ? st.material : 'wood', x, y);
    this.scene.tweens.add({
      targets: gameObject,
      alpha: 0,
      scale: '+=0.3',
      duration: 250,
      onComplete: () => gameObject.destroy(),
    });
    if (this.scene.cache.audio.exists('sfx_break')) {
      this.scene.sound.play('sfx_break', { volume: 0.25 });
    }
  }

  private spawnDebris(material: BlockMaterial, x: number, y: number) {
    const key = material === 'wood' ? 'debris_wood' : material === 'stone' ? 'debris_stone' : 'debris_wood';
    for (let i = 0; i < 3; i++) {
      const d = this.scene.add.image(x, y, key).setDepth(7).setScale(0.5);
      this.scene.tweens.add({
        targets: d,
        x: x + (Math.random() - 0.5) * 80,
        y: y + Math.random() * 60,
        alpha: 0,
        duration: 500,
        onComplete: () => d.destroy(),
      });
    }
  }

  killEnemy(gameObject: Phaser.Types.Physics.Matter.Image) {
    if (this.disposed) return;
    const idx = this.enemies.indexOf(gameObject);
    if (idx >= 0) { this.enemies.splice(idx, 1); }
    const { x, y } = gameObject;
    const fx = this.scene.add.image(x, y, 'explosion').setDepth(15).setScale(0.6);
    this.scene.tweens.add({
      targets: fx, scale: 1, alpha: 0, duration: 400, ease: 'Quad.out',
      onComplete: () => fx.destroy(),
    });
    if (this.scene.cache.audio.exists('sfx_die')) {
      this.scene.sound.play('sfx_die', { volume: 0.2 });
    }
  }

  getEnemies(): Phaser.Types.Physics.Matter.Image[] {
    return this.enemies.filter((e) => e && e.body && e.active);
  }

  getBlocks(): Phaser.Types.Physics.Matter.Image[] {
    return [...this.blocks.keys()].filter((b) => b && b.body && b.active);
  }

  nextLevel() {
    this._levelIndex += 1;
    this.clearLevel();
    this.buildLevel();
  }

  restartLevel() {
    this.clearLevel();
    this.buildLevel();
  }

  clearLevel() {
    if (this.disposed) return;
    for (const img of this.blocks.keys()) {
      img.destroy();
    }
    this.blocks.clear();
    for (const e of this.enemies) {
      e.destroy();
    }
    this.enemies = [];
  }

  update(_time: number, _delta: number) {
    for (const e of this.enemies) {
      if (e && e.body) {
        const b = e.body as any;
        if (!b.sleeping) {
          if (b.position.y > GROUND_Y + 80) {
            this.killEnemy(e);
          }
        }
      }
    }
  }

  destroy() {
    if (this.disposed) return;
    this.disposed = true;
    this.clearLevel();
  }
}
