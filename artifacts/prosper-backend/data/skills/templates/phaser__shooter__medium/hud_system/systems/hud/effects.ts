import { HUD_COLORS, HUD_DEPTH, HUD_TIMING } from './constants';

export interface HUDEffectContext {
  addRectangle(
    x: number,
    y: number,
    width: number,
    height: number,
    color: number,
    alpha: number
  ): { setDepth: (d: number) => void; setAlpha: (a: number) => void; destroy: () => void };
  addText(
    x: number,
    y: number,
    text: string,
    style: Record<string, unknown>
  ): {
    setDepth: (d: number) => void;
    setOrigin: (x: number, y: number) => void;
    setAlpha: (a: number) => void;
    destroy: () => void;
  };
  tweens: {
    add(config: Record<string, unknown>): unknown;
  };
  cameras: {
    main: {
      shake(duration: number, intensity: number): void;
      flash(duration: number, r: number, g: number, b: number): void;
    };
  };
}

export function flashScreen(ctx: HUDEffectContext, color: number = HUD_COLORS.danger): void {
  ctx.cameras.main.flash(HUD_TIMING.flashDuration, color, color, color);
}

export function shakeCamera(ctx: HUDEffectContext): void {
  ctx.cameras.main.shake(HUD_TIMING.shakeDuration, HUD_TIMING.shakeIntensity);
}

export function spawnFloatingText(
  ctx: HUDEffectContext,
  x: number,
  y: number,
  message: string,
  color: string = HUD_COLORS.score
): void {
  const text = ctx.addText(x, y, message, {
    fontFamily: 'monospace',
    fontSize: '16px',
    color,
  });
  text.setOrigin(0.5, 0.5);
  text.setDepth(HUD_DEPTH.effect);
  ctx.tweens.add({
    targets: text,
    y: y - 40,
    alpha: 0,
    duration: HUD_TIMING.fadeDuration,
    onComplete: () => {
      text.destroy();
    },
  });
}

export function pulseOverlay(
  ctx: HUDEffectContext,
  width: number,
  height: number
): void {
  const overlay = ctx.addRectangle(
    width / 2,
    height / 2,
    width,
    height,
    HUD_COLORS.danger,
    0.25
  );
  overlay.setDepth(HUD_DEPTH.overlay);
  ctx.tweens.add({
    targets: overlay,
    alpha: 0,
    duration: HUD_TIMING.pulseDuration,
    onComplete: () => {
      overlay.destroy();
    },
  });
}