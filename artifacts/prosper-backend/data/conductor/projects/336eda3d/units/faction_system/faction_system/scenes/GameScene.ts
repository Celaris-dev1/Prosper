import { FactionService } from '../services';
import { Faction } from '../models';

export class GameScene {
  private factionService: FactionService;

  constructor() {
    this.factionService = new FactionService();
  }

  init(): void {
    const faction = this.factionService.createFaction('f1', 'Rebels', 'A group fighting for freedom');
    this.factionService.addMember('f1', { id: 'm1', name: 'Luke', role: 'Leader' });
    console.log(`Faction created: ${faction.name}`);
  }
}