import { Resource, MarketOrder, PlayerState } from './models';

export class EconomyService {
  private player: PlayerState = { credits: 1000, inventory: [] };
  private market: MarketOrder[] = [];

  constructor() {
    this.market.push({ id: '1', resourceId: 'iron', quantity: 100, price: 10, type: 'sell' });
    this.market.push({ id: '2', resourceId: 'gold', quantity: 50, price: 100, type: 'sell' });
  }

  getPlayerState(): PlayerState {
    return this.player;
  }

  buyResource(resourceId: string, quantity: number): boolean {
    const order = this.market.find(o => o.resourceId === resourceId && o.type === 'sell');
    if (!order || order.quantity < quantity) return false;
    const cost = order.price * quantity;
    if (this.player.credits < cost) return false;
    this.player.credits -= cost;
    const existing = this.player.inventory.find(r => r.id === resourceId);
    if (existing) {
      existing.quantity += quantity;
    } else {
      this.player.inventory.push({ id: resourceId, name: resourceId, quantity, price: order.price });
    }
    order.quantity -= quantity;
    return true;
  }

  sellResource(resourceId: string, quantity: number): boolean {
    const item = this.player.inventory.find(r => r.id === resourceId);
    if (!item || item.quantity < quantity) return false;
    const order = this.market.find(o => o.resourceId === resourceId && o.type === 'buy');
    const price = order ? order.price : 5;
    this.player.credits += price * quantity;
    item.quantity -= quantity;
    return true;
  }
}