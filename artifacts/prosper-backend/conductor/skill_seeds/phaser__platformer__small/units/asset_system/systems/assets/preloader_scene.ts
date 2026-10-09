import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, SCENE_KEYS, applyKnobs } from '../../../core_config/systems/core/config';
import { IMAGE_ASSETS, AUDIO_ASSETS } from './asset_keys';
import { registerAnimations } from './animations';
import { applyMute } from './audio';
import { applyHero } from '../../../player_controller/systems/player/hero';

// Boot scene: loads every asset once (with a progress bar), registers the
// animations, then hands off to the main menu. Other scenes only refer to
// the texture/audio keys; none of them load files themselves.
export class PreloaderScene extends Phaser.Scene {
  constructor() {
    super(SCENE_KEYS.PRELOADER);
  }

  preload(): void {
    this.load.json('config', 'asset_manifest/config.json');
    const barW = 420;
    const x = (GAME_WIDTH - barW) / 2;
    const y = GAME_HEIGHT / 2;
    this.add.text(GAME_WIDTH / 2, y - 48, 'Loading…', {
      fontFamily: 'Arial, sans-serif', fontSize: '28px', color: '#ffffff',
    }).setOrigin(0.5);
    const frame = this.add.graphics();
    frame.lineStyle(3, 0xffffff, 1).strokeRect(x - 4, y - 4, barW + 8, 28);
    const bar = this.add.graphics();
    this.load.on('progress', (p: number) => {
      bar.clear().fillStyle(0xffd23f, 1).fillRect(x, y, barW * p, 20);
    });
    this.load.on('loaderror', (file: { key: string; src: string }) => {
      console.error(`asset failed to load: ${file.key} (${file.src})`);
    });

    for (const a of IMAGE_ASSETS) this.load.image(a.key, a.path);
    for (const a of AUDIO_ASSETS) this.load.audio(a.key, a.path);
  }

  create(): void {
    applyKnobs(this.cache.json.get('config') || {});
    applyHero(this, String((this.cache.json.get('config') || {}).hero || 'kenney'));
    keyOutWhite(this, 'background', 'background_hills');
    registerAnimations(this);
    applyMute(this);
    this.scene.start(SCENE_KEYS.MAIN_MENU);
  }
}

// Kenney's background_color_hills paints its sky area opaque white. Build a
// copy with near-white pixels made transparent so the sky layer shows through
// behind the hills (the white edge follows the hill outline, so cropping
// can't remove it).
function keyOutWhite(scene: Phaser.Scene, srcKey: string, outKey: string): void {
  if (scene.textures.exists(outKey) || !scene.textures.exists(srcKey)) return;
  const img = scene.textures.get(srcKey).getSourceImage() as HTMLImageElement;
  const tex = scene.textures.createCanvas(outKey, img.width, img.height);
  if (!tex) return;
  const ctx = tex.getContext();
  ctx.drawImage(img, 0, 0);
  const data = ctx.getImageData(0, 0, img.width, img.height);
  const px = data.data;
  for (let i = 0; i < px.length; i += 4) {
    if (px[i] > 245 && px[i + 1] > 245 && px[i + 2] > 245) px[i + 3] = 0;
  }
  ctx.putImageData(data, 0, 0);
  tex.refresh();
}
