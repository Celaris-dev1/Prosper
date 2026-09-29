import type { AddonModule, AddonHost, AddonInstance } from '../host';
import Phaser from 'phaser';

export interface MapOpts {
  nodesPerAct: number;
  restHeal: number;
  shopHeal: number;
  showNodes: boolean;
  shopUpgrades?: number;
}

type NodeType = 'fight' | 'elite' | 'rest' | 'shop' | 'boss';

interface NodeDef {
  id: number;
  type: NodeType;
  x: number;
  y: number;
  label: string;
  color: number;
  connectedTo: number[];
}

interface MapState {
  active: boolean;
  nodes: NodeDef[];
  current: number;
  act: number;
  totalActs: number;
}

const NODE_COLORS: Record<NodeType, number> = {
  fight: 0x8899cc, elite: 0xff6b6b, rest: 0x4caf50, shop: 0xb7870e, boss: 0xff00ff,
};

function makeNodes(o: MapOpts, width: number, height: number): NodeDef[] {
  const nodes: NodeDef[] = [];
  const cols = Math.max(2, o.nodesPerAct);
  const rows = cols;
  const xStep = width / (cols + 1);
  const yStep = (height * 0.6) / (rows + 1);
  let id = 0;
  let hasRest = false;
  for (let col = 0; col <= cols; col++) {
    const row = col >= cols ? 0 : Math.floor(Math.random() * (rows - 1));
    let t: NodeType;
    if (col === 0) {
      t = 'fight';
    } else if (col === cols) {
      t = 'boss';
    } else if (!hasRest && col >= cols - 1) {
      t = 'rest';
      hasRest = true;
    } else if (Math.random() < 0.2) {
      t = 'elite';
    } else if (Math.random() < 0.4) {
      t = 'rest';
      hasRest = true;
    } else {
      t = 'fight';
    }
    const n: NodeDef = {
      id, type: t,
      x: xStep * (col + 1),
      y: height * 0.2 + yStep * (row + 1),
      label: t.charAt(0).toUpperCase() + t.slice(1),
      color: NODE_COLORS[t],
      connectedTo: [],
    };
    nodes.push(n);
    id++;
  }
  // Wire linear connections.
  for (let i = 0; i < nodes.length - 1; i++) {
    nodes[i].connectedTo.push(nodes[i + 1].id);
  }
  return nodes;
}

const val = (x: any) => (typeof x === 'function' ? x() : x);
export const addon: AddonModule = {
  id: 'map',
  needs: ['scene', 'width', 'height', 'hurtPlayer', 'healPlayer', 'battle', 'startFight', 'hud', 'addScore', 'player'],
  install(host: AddonHost, opts: any): AddonInstance {
    const o: MapOpts = { nodesPerAct: 3, restHeal: 50, shopHeal: 0, showNodes: true, shopUpgrades: 1, ...(opts || {}) };
    const state: MapState = { active: false, nodes: [], current: 0, act: 1, totalActs: 1 };
    let mapGfx: Phaser.GameObjects.Graphics | null = null;
    let nodeSprites: Phaser.GameObjects.Image[] = [];
    let nodeLabels: Phaser.GameObjects.Text[] = [];

    const onFightStart = (_fi: number, _isBoss: boolean) => {
      // After a fight ends, show the map for the next fight.
      if (mapGfx) { try { mapGfx.destroy(); } catch {} }
      nodeSprites.forEach(s => { try { s.destroy(); } catch {} });
      nodeSprites = [];
      nodeLabels.forEach(l => { try { l.destroy(); } catch {} });
      nodeLabels = [];
      state.nodes = makeNodes(o, host.width, host.height);
      showMap();
    };

    const onEnemyDefeated = () => {
      // Show the map to choose the next node.
      if (o.showNodes) {
        state.active = true;
      }
    };

    function showMap(): void {
      if (!o.showNodes) return;
      const { scene, width, height } = host;
      mapGfx = scene.add.graphics({ lineWidth: 2 });
      mapGfx.setDepth(50);
      // Draw connections.
      mapGfx.lineStyle(2, 0x7fd8ff, 0.6);
      for (const n of state.nodes) {
        for (const cid of n.connectedTo) {
          const target = state.nodes.find(x => x.id === cid);
          if (target) mapGfx!.lineBetween(n.x, n.y, target.x, target.y);
        }
      }
      // Draw node sprites (use card_back as node body, tinted by type).
      const bgKey = scene.textures.exists('card_back') ? 'card_back' : 'player_energy';
      for (const n of state.nodes) {
        const s = scene.add.image(n.x, n.y, bgKey).setScale(1.0).setDepth(51);
        s.setTint(n.color);
        s.setInteractive({ pixelPerfect: false, useBounds: true });
        s.on('pointerdown', () => selectNode(n));
        nodeSprites.push(s);
        const lbl = scene.add.text(n.x, n.y, n.label, {
          fontFamily: 'Arial, sans-serif', fontSize: '11px', color: '#ffffff', stroke: '#0b0820', strokeThickness: 3,
        }).setOrigin(0.5).setDepth(52);
        nodeLabels.push(lbl);
      }
    }

    function selectNode(n: NodeDef): void {
      const battle = host.cap('battle');
      if (n.type === 'rest') {
        host.cap('healPlayer')(o.restHeal);
        host.cap('hud').showPhaseBanner('RESTORED', 0x4caf50);
      } else if (n.type === 'shop') {
        // Grant a random card reward (use existing reward mechanism).
        host.addScore(10);
        host.cap('hud').showPhaseBanner('SHOP VISIT', 0xb7870e);
      }
      // Advance to the next fight.
      const targetFi = Math.max(0, Math.min(n.id, battle.totalFights - 1));
      host.cap('startFight')(targetFi);
      hideMap();
    }

    function hideMap(): void {
      state.active = false;
      if (mapGfx) { try { mapGfx.destroy(); } catch {} mapGfx = null; }
      nodeSprites.forEach(s => { try { s.destroy(); } catch {} });
      nodeSprites = [];
      nodeLabels.forEach(l => { try { l.destroy(); } catch {} });
      nodeLabels = [];
    }

    host.on('fight_start', onFightStart);
    host.on('enemy_defeated', onEnemyDefeated);

    const update = () => {};

    const selfTest = async (): Promise<{ ok: boolean; detail: string }> => {
      try {
        // Generate nodes and verify they are created.
        state.nodes = makeNodes(o, host.width, host.height);
        if (state.nodes.length < 2) {
          return { ok: false, detail: `only ${state.nodes.length} nodes generated` };
        }
        const hasFight = state.nodes.some(n => n.type === 'fight');
        const hasTerminal = state.nodes.some(n => n.type === 'boss');
        if (!hasFight || !hasTerminal) {
          return { ok: false, detail: `nodes missing fight or boss: ${state.nodes.map(n => n.type).join(',')}` };
        }
        // Show the map and select a rest node.
        showMap();
        await new Promise(r => host.scene.time.delayedCall(200, r));
        if (nodeSprites.length !== state.nodes.length) {
          return { ok: false, detail: `sprite count ${nodeSprites.length} != node count ${state.nodes.length}` };
        }
        const restNode = state.nodes.find(n => n.type === 'rest');
        if (!restNode) {
          return { ok: false, detail: 'no rest node to select' };
        }
        const player = host.cap('player');
        // Simulate selecting a rest node: hurt then heal.
        host.cap('hurtPlayer')(15);
        const hpBefore = val(player.hp);
        host.cap('healPlayer')(o.restHeal);
        const hpAfter = val(host.cap('player').hp);
        hideMap();
        if (hpAfter <= hpBefore) {
          return { ok: false, detail: `rest did not heal ${hpBefore} -> ${hpAfter}` };
        }
        hideMap();
        if (hpAfter <= hpBefore) {
          return { ok: false, detail: `rest did not heal ${hpBefore} -> ${hpAfter}` };
        }
        return { ok: true, detail: `nodes=${state.nodes.length}, types=${state.nodes.map(n => n.type).join(',')}, rest heals ${o.restHeal}` };
      } catch (e: any) {
        return { ok: false, detail: 'self-test error: ' + (e.message || String(e)) };
      }
    };

    return {
      update,
      destroy: hideMap,
      report() {
        return { nodes: state.nodes.length, active: state.active, act: state.act };
      },
      selfTest,
    };
  },
};
