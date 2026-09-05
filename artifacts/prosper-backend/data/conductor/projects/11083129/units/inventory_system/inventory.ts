/**
 * Simple inventory system for the Aetherfall Chronicles.
 * Items can stack, be equipped, and persisted to a backend.
 */

export interface Item {
  /** Unique identifier for the item type */
  id: string;
  /** Human‑readable name */
  name: string;
  /** Maximum stack size for this item type */
  maxStack: number;
  /** Optional stats when equipped */
  stats?: {
    attack?: number;
    defense?: number;
    [key: string]: number | undefined;
  };
}

/** Represents a stack of a particular item */
export interface ItemStack {
  item: Item;
  quantity: number;
}

/** Inventory slots – 0‑based indices */
export type SlotIndex = number;

/**
 * Inventory service handling storage, equipment, and server sync.
 */
export class Inventory {
  /** Number of generic slots (e.g., 20) */
  private readonly capacity: number;
  /** Array of item stacks, undefined means empty slot */
  private slots: (ItemStack | undefined)[];
  /** Currently equipped items per slot (e.g., weapon, armor) */
  private equipment: Map<string, ItemStack>;

  constructor(capacity: number = 20) {
    this.capacity = capacity;
    this.slots = new Array<ItemStack | undefined>(capacity);
    this.equipment = new Map();
  }

  /** Find first empty slot index or -1 */
  private findEmptySlot(): SlotIndex {
    for (let i = 0; i < this.capacity; i++) {
      if (!this.slots[i]) return i;
    }
    return -1;
  }

  /** Add an item to the inventory, respecting stacking rules */
  addItem(item: Item, quantity: number = 1): boolean {
    // Try to stack onto existing stacks first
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
    // Place remaining items into empty slots
    while (quantity > 0) {
      const emptyIdx = this.findEmptySlot();
      if (emptyIdx === -1) return false; // inventory full
      const toPlace = Math.min(item.maxStack, quantity);
      this.slots[emptyIdx] = { item, quantity: toPlace };
      quantity -= toPlace;
      this.syncSlot(emptyIdx);
    }
    return true;
  }

  /** Remove a quantity of an item; returns true if successful */
  removeItem(itemId: string, quantity: number = 1): boolean {
    for (let i = 0; i < this.capacity; i++) {
      const stack = this.slots[i];
      if (stack && stack.item.id === itemId) {
        if (stack.quantity < quantity) continue;
        stack.quantity -= quantity;
        if (stack.quantity === 0) this.slots[i] = undefined;
        this.syncSlot(i);
        return true;
      }
    }
    return false;
  }

  /** Equip an item from a slot into a named equipment slot */
  equip(slotIdx: SlotIndex, equipSlot: string): boolean {
    const stack = this.slots[slotIdx];
    if (!stack) return false;
    // For simplicity, only allow one item per equipment slot
    this.equipment.set(equipSlot, { item: stack.item, quantity: 1 });
    // Reduce inventory count
    this.removeItem(stack.item.id, 1);
    this.syncEquipment(equipSlot);
    return true;
  }

  /** Unequip from a named slot back into inventory */
  unequip(equipSlot: string): boolean {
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
  getSlots(): ReadonlyArray<ItemStack | undefined> {
    return this.slots;
  }

  /** Get currently equipped items */
  getEquipment(): ReadonlyMap<string, ItemStack> {
    return this.equipment;
  }

  /** Synchronize a single slot with the backend */
  private async syncSlot(idx: SlotIndex) {
    const payload = {
      slot: idx,
      stack: this.slots[idx] ?? null
    };
    try {
      await fetch(`${window.API_BASE_URL}/inventory/slot`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
    } catch (e) {
      console.error('Failed to sync inventory slot', e);
    }
  }

  /** Synchronize equipment changes */
  private async syncEquipment(equipSlot: string) {
    const payload = {
      slot: equipSlot,
      item: this.equipment.get(equipSlot) ?? null
    };
    try {
      await fetch(`${window.API_BASE_URL}/inventory/equip`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
    } catch (e) {
      console.error('Failed to sync equipment', e);
    }
  }
}