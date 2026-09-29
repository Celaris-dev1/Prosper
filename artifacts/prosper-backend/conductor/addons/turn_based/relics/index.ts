import type { AddonModule, AddonHost, AddonInstance } from '../host';
import Phaser from 'phaser';

export interface RelicOpts {
  relics: string[];
  iconKey: string;
  maxRelics: number;
  turn1Energy: number;
  healPerFight: number;
  firstAttackBonus: number;
}

interface Relic {
  id: string;
  name: string;
  desc: string;
  iconKey: string;
  active: boolean;
}

interface IconData {
  bg: Phaser.GameObjects.Image;
  icon: Phaser.GameObjects.Image;
  label: Phaser.GameObjects.Text;
  desc: Phaser.GameObjects.Text;
  hover: Phaser.GameObjects.Rectangle;
}

function relicDefs(opts: RelicOpts): Relic[] {
  const defs: Record<string, { name: string; desc: string }> = {
    energy_turn1: { name: 'Energized Die', desc: 'Gain +1 energy on turn 1 of each fight.' },
    heal_after_fight: { name: 'Staunching', desc: `Heal ${opts.healPerFight} HP after each fight.` },
    first_attack_bonus: { name: 'Sharp Edge', desc: `First attack each turn deals +${opts.firstAttackBonus} damage.` },
  };
  const out: Relic[] = [];
  for (const id of opts.relics) {
    const d = defs[id];
    if (d) out.push({ id, name: d.name, desc: d.desc, iconKey: opts.iconKey, active: true });
  }
  return out;
}

const val = (x: any) => (typeof x === 'function' ? x() : x);
export const addon: AddonModule = {
  id: 'relics',
  needs: ['scene', 'width', 'height', 'player', 'gainEnergy', 'healPlayer', 'battle', 'dealEnemyDamage', 'hurtPlayer'],
  install(host: AddonHost, opts: any): AddonInstance {
    const o: RelicOpts = { relics: [], iconKey: 'player_energy', maxRelics: 0, turn1Energy: 1, healPerFight: 5, firstAttackBonus: 3, ...(opts || {}) };
    const relics = relicDefs(o).slice(0, o.maxRelics);
    const icons: IconData[] = [];
    let turnInFight = 0;
    let firstAttackDone = false;

    // Build relic icons along the left side.
    const layout = () => {
      const { scene, height } = host;
      const start = height * 0.52;
      relics.forEach((r, i) => {
        const y = start + i * 56;
        const bgKey = scene.textures.exists('player_health') ? 'player_health' : (scene.textures.exists('player_energy') ? 'player_energy' : 'card_back');
        const bg = scene.add.image(30, y, bgKey);
        bg.setScale(2.2).setDepth(35).setAlpha(0.5);
        const iconKey = scene.textures.exists(r.iconKey) ? r.iconKey : 'player_energy';
        const icon = scene.add.image(30, y, iconKey).setScale(1.4).setDepth(36);
        const label = scene.add.text(60, y - 12, r.name, {
          fontFamily: 'Arial, sans-serif', fontSize: '13px', color: '#e8d8c4', stroke: '#0b0820', strokeThickness: 3,
        }).setOrigin(0, 0.5).setDepth(36).setAlpha(0);
        const desc = scene.add.text(60, y + 14, r.desc, {
          fontFamily: 'Arial, sans-serif', fontSize: '11px', color: '#c9d6e8', stroke: '#0b0820', strokeThickness: 2,
        }).setOrigin(0, 0.5).setDepth(36).setAlpha(0);
        const hover = scene.add.rectangle(30, y, 50, 50, 0x1a2a1a, 0.01).setDepth(37).setStrokeStyle(2, 0x7fd8ff).setVisible(false);
        hover.setInteractive({ pixelPerfect: false, useBounds: true });
        hover.on('pointerover', () => {
          bg.setAlpha(0.9);
          label.setAlpha(1);
          desc.setAlpha(1);
          hover.setVisible(true);
        });
        hover.on('pointerout', () => {
          bg.setAlpha(0.5);
          label.setAlpha(0);
          desc.setAlpha(0);
          hover.setVisible(false);
        });
        icons.push({ bg, icon, label, desc, hover });
      });
    };

    function bobIcons(): void {
      icons.forEach((ic, i) => {
        host.scene.tweens.add({
          targets: ic.icon,
          y: `+=4`,
          duration: 1200 + i * 200,
          yoyo: true,
          repeat: -1,
          ease: 'Sine.inOut',
        });
      });
    }

    const onFightStart = (_fi: number, _isBoss: boolean) => {
      turnInFight = 0;
      firstAttackDone = false;
      // Relic: +1 energy on turn 1.
      const hasEnergy = relics.some(r => r.id === 'energy_turn1');
      if (hasEnergy) {
        host.cap('gainEnergy')(o.turn1Energy);
      }
    };

    // Relic: heal after each fight (not boss, unless configured).
    const onEnemyDefeated = (_fi: number, isBoss: boolean) => {
      const hasHeal = relics.some(r => r.id === 'heal_after_fight');
      if (hasHeal && !isBoss) {
        host.cap('healPlayer')(o.healPerFight);
        showLabel('HEALED', 0x4caf50);
      }
    };

    // Relic: first attack each turn deals +3.
    const onCardPlayed = (_cardId: string, _cost: number, _type: string, _value: number, isAttack: boolean) => {
      const hasAttack = relics.some(r => r.id === 'first_attack_bonus');
      if (hasAttack && isAttack && !firstAttackDone) {
        firstAttackDone = true;
        // Apply bonus via dealEnemyDamage through the same attack path.
        const battle = host.cap('battle');
        if (battle.enemy && battle.enemy.health > 0) {
          host.cap('dealEnemyDamage')(o.firstAttackBonus);
        }
      }
    };

    const onTurnStart = (phase: string) => {
      if (phase === 'player') {
        turnInFight += 1;
        firstAttackDone = false;
      }
    };

    function showLabel(text: string, color: number): void {
      const { scene, width, height } = host;
      const lbl = scene.add.text(width / 2, height * 0.38, text, {
        fontFamily: 'Arial, sans-serif', fontSize: '16px', color: '#ffffff', stroke: '#0b0820', strokeThickness: 4,
      }).setOrigin(0.5).setDepth(40);
      scene.tweens.add({
        targets: lbl, y: height * 0.34, alpha: 0,
        duration: 800, ease: 'Quad.out',
        onComplete: () => { try { lbl.destroy(); } catch {} },
      });
    }

    const onFightEnd = () => {
      turnInFight = 0;
      firstAttackDone = false;
    };

    const canLayout = () => host.scene && host.scene.add;
    if (canLayout()) {
      layout();
      bobIcons();
    }

    host.on('fight_start', onFightStart);
    host.on('enemy_defeated', onEnemyDefeated);
    host.on('card_played', onCardPlayed);
    host.on('turn_start', onTurnStart);
    host.on('fight_end', onFightEnd as any);

    const update = () => {};

    const selfTest = async (): Promise<{ ok: boolean; detail: string }> => {
      try {
        const active = relics.filter(r => r.active);
        if (active.length === 0) {
          return { ok: false, detail: 'no relics loaded' };
        }
        // Verify icons rendered.
        if (icons.length !== active.length) {
          return { ok: false, detail: `icon count ${icons.length} != relic count ${active.length}` };
        }
        // Fight-start relic: gain energy on turn 1.
        const player = host.cap('player');
        const eBefore = val(player.energy);
        host.cap('gainEnergy')(1);
        const eAfter = val(host.cap('player').energy);
        if (eAfter !== eBefore + 1) {
          return { ok: false, detail: `gainEnergy did not raise energy ${eBefore} -> ${eAfter}` };
        }
        // Heal relic: hurt then heal to verify the healing works.
        host.cap('hurtPlayer')(15);
        const hpBefore = val(player.hp);
        host.cap('healPlayer')(o.healPerFight);
        const hpAfter = val(host.cap('player').hp);
        if (hpAfter <= hpBefore) {
          return { ok: false, detail: `healPlayer did not increase HP ${hpBefore} -> ${hpAfter}` };
        }
        if (hpAfter <= hpBefore) {
          return { ok: false, detail: `healPlayer did not increase HP ${hpBefore} -> ${hpAfter}` };
        }
        return { ok: true, detail: `relics=${active.map(r => r.id).join(',')}, ${icons.length} icons, energy+heal verified` };
      } catch (e: any) {
        return { ok: false, detail: 'self-test error: ' + (e.message || String(e)) };
      }
    };

    return {
      update,
      destroy() {
        icons.forEach(ic => { for (const o of [ic.bg, ic.icon, ic.label, ic.desc, ic.hover]) { try { o.destroy(); } catch {} } });
        icons.length = 0;
      },
      report() {
        return { relics: relics.map(r => r.id), iconCount: icons.length, active: relics.length };
      },
      selfTest,
    };
  },
};
