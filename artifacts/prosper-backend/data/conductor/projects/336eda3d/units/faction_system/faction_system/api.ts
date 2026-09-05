import { Faction, FactionMember } from './models';
import { FactionService } from './services';

const service = new FactionService();

export function createFaction(id: string, name: string, description: string): Faction {
  return service.createFaction(id, name, description);
}

export function getFaction(id: string): Faction | undefined {
  return service.getFaction(id);
}

export function addMember(factionId: string, member: FactionMember): void {
  service.addMember(factionId, member);
}

export function listFactions(): Faction[] {
  return service.listFactions();
}