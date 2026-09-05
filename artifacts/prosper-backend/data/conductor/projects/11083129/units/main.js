// ../../../../../tmp/tmpbrdndlf3/main.js
import Phaser from "phaser";
var Inventory = class {
  /** Number of generic slots (e.g., 20) */
  capacity;
  /** Array of item stacks, undefined means empty slot */
  slots;
  /** Currently equipped items per slot (e.g., weapon, armor) */
  equipment;
  constructor(capacity = 20) {
    this.capacity = capacity;
    this.slots = new Array(capacity);
    this.equipment = /* @__PURE__ */ new Map();
  }
  /** Find first empty slot index or -1 */
  findEmptySlot() {
    for (let i = 0; i < this.capacity; i++) {
      if (!this.slots[i]) return i;
    }
    return -1;
  }
  /** Add an item to the inventory, respecting stacking rules */
  addItem(item, quantity = 1) {
    for (let i = 0; i < this.capacity; i++) {
      const stack = this.slots[i];
      if (stack && stack.item.id === item.id && stack.quantity < item.maxStack) {
        const space = item.maxStack - stack.quantity;
        const toAdd = Math.min(space, quantity);
        stack.quantity += toAdd;
        quantity -= toAdd;
        if (quantity === 0) {
          this.syncSlot(i);
          return true;
        }
      }
    }
    while (quantity > 0) {
      const emptyIdx = this.findEmptySlot();
      if (emptyIdx === -1) return false;
      const toPlace = Math.min(item.maxStack, quantity);
      this.slots[emptyIdx] = { item, quantity: toPlace };
      quantity -= toPlace;
      this.syncSlot(emptyIdx);
    }
    return true;
  }
  /** Remove a quantity of an item; returns true if successful */
  removeItem(itemId, quantity = 1) {
    for (let i = 0; i < this.capacity; i++) {
      const stack = this.slots[i];
      if (stack && stack.item.id === itemId) {
        if (stack.quantity < quantity) continue;
        stack.quantity -= quantity;
        if (stack.quantity === 0) this.slots[i] = void 0;
        this.syncSlot(i);
        return true;
      }
    }
    return false;
  }
  /** Equip an item from a slot into a named equipment slot */
  equip(slotIdx, equipSlot) {
    const stack = this.slots[slotIdx];
    if (!stack) return false;
    this.equipment.set(equipSlot, { item: stack.item, quantity: 1 });
    this.removeItem(stack.item.id, 1);
    this.syncEquipment(equipSlot);
    return true;
  }
  /** Unequip from a named slot back into inventory */
  unequip(equipSlot) {
    const equipped = this.equipment.get(equipSlot);
    if (!equipped) return false;
    const success = this.addItem(equipped.item, 1);
    if (success) {
      this.equipment.delete(equipSlot);
      this.syncEquipment(equipSlot);
    }
    return success;
  }
  /** Get a snapshot of current slots (read‑only) */
  getSlots() {
    return this.slots;
  }
  /** Get currently equipped items */
  getEquipment() {
    return this.equipment;
  }
  /** Synchronize a single slot with the backend */
  async syncSlot(idx) {
    const payload = {
      slot: idx,
      stack: this.slots[idx] ?? null
    };
    try {
      await fetch(`${window.API_BASE_URL}/inventory/slot`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
    } catch (e) {
      console.error("Failed to sync inventory slot", e);
    }
  }
  /** Synchronize equipment changes */
  async syncEquipment(equipSlot) {
    const payload = {
      slot: equipSlot,
      item: this.equipment.get(equipSlot) ?? null
    };
    try {
      await fetch(`${window.API_BASE_URL}/inventory/equip`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
    } catch (e) {
      console.error("Failed to sync equipment", e);
    }
  }
};
var GameScene = class extends Phaser.Scene {
  preload() {
    this.load.image("player", "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAQAAADZc7J/AAAAFklEQVR42mNk+M9Qz0AEYBxVSFIAABcAAf+XK6EAAAAASUVORK5CYII=");
  }
  create() {
    this.player = this.add.rectangle(100, 300, 32, 32, 6737151);
    this.physics.add.existing(this.player);
    this.player.body.setCollideWorldBounds(true);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.add.text(10, 10, "Score: 0", { fontSize: "16px", color: "#fff" }).setDepth(1);
    this.score = 0;
    this.gameOver = false;
    this.inventory = new Inventory(10);
    const potion = { id: "potion", name: "Health Potion", maxStack: 5 };
    this.inventory.addItem(potion, 3);
  }
  update(_time, _delta) {
    if (this.gameOver) return;
    const speed = 200;
    const body = this.player.body;
    body.setVelocity(0);
    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    }
    if (this.cursors.up?.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(speed);
    }
    this.score += delta * 0.01;
    const scoreText = this.children.getByName("scoreText");
    if (scoreText) {
      scoreText.setText("Score: " + Math.floor(this.score));
    }
    if (Phaser.Input.Keyboard.JustDown(this.cursors.space)) {
      const potionId = "potion";
      const removed = this.inventory.removeItem(potionId, 1);
      if (removed) {
        console.log("Consumed a health potion!");
      } else {
        console.log("No potions left.");
      }
    }
  }
  player;
  cursors;
  inventory;
  score = 0;
  gameOver = false;
  constructor() {
    super("GameScene");
  }
};
var config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  backgroundColor: "#222222",
  physics: {
    default: "arcade",
    arcade: {
      gravity: { y: 0 },
      debug: false
    }
  },
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  scene: [class _ProsperStep0 extends GameScene {
    step(t, d) {
      if (this.update && !this._prosper_step_ran) {
        this._prosper_step_ran = true;
        this.sys.emit("step", t, d);
      }
      if (this.update) this.update.call(this, t, d);
    }
  }]
};
window.game = window.game = window.game = window.game = window.game = new Phaser.Game(config);
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
export {
  GameScene
};
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
