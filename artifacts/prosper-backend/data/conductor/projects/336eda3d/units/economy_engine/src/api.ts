import { EconomyService } from './economyService';
import { PlayerState } from './models';

export class Api {
  private economy: EconomyService;

  constructor() {
    this.economy = new EconomyService();
  }

  getPlayerState(): PlayerState {
    return this.economy.getPlayerState();
  }

  buyResource(resourceId: string, quantity: number): boolean {
    return this.economy.buyResource(resourceId, quantity);
  }

  sellResource(resourceId: string, quantity: number): boolean {
    return this.economy.sellResource(resourceId, quantity);
  }
}