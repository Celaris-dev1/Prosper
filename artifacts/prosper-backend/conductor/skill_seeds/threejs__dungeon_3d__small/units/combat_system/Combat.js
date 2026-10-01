// Melee resolution and floating damage numbers. The hero's swing hits every living enemy inside a cone in front of
// the hero at the moment of the strike; pickups, chests, the key and the gate are resolved by proximity.
import * as THREE from 'three';
import { HERO } from '../player_controller/Hero.js';

export function swingTargets(hero, enemies) {
  const f = hero.facingVector(), out = [];
  for (const e of enemies) {
    if (e.dead) continue;
    const d = e.pos.clone().sub(hero.pos).setY(0), dist = d.length();
    if (dist > HERO.range + e.radius) continue;
    if (dist < 0.8 || Math.acos(Math.max(-1, Math.min(1, f.dot(d.normalize())))) <= HERO.arc) out.push(e);
  }
  return out;
}

export class Floaters {
  constructor(game) { this.game = game; this.items = []; }
  add(text, pos, color = '#fff') {
    const c = document.createElement('canvas'); c.width = 256; c.height = 64;
    const g = c.getContext('2d'); g.font = 'bold 40px sans-serif'; g.textAlign = 'center'; g.lineWidth = 6; g.strokeStyle = '#000'; g.strokeText(text, 128, 46); g.fillStyle = color; g.fillText(text, 128, 46);
    const tex = new THREE.CanvasTexture(c), spr = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false }));
    spr.scale.set(3.2, 0.8, 1); spr.position.copy(pos).setY(2.4); spr.renderOrder = 10; this.game.scene.add(spr);
    this.items.push({ spr, t: 0 });
  }
  update(dt) {
    for (const f of this.items) { f.t += dt; f.spr.position.y += dt * 1.4; f.spr.material.opacity = Math.max(0, 1 - f.t / 0.9); }
    this.items = this.items.filter((f) => { if (f.t < 0.9) return true; this.game.scene.remove(f.spr); f.spr.material.map.dispose(); f.spr.material.dispose(); return false; });
  }
}
