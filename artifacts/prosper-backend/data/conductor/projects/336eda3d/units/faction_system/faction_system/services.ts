import { Faction, FactionMember } from './models';

export class FactionService {
  private factions: Map<string, Faction> = new Map();

  createFaction(id: string, name: string, description: string): Faction {
    const faction: Faction = { id, name, description, members: [] };
    this.factions.set(id, faction);
    return faction;
  }

  getFaction(id: string): Faction | undefined {
    return this.factions.get(id);
  }

  addMember(factionId: string, member: FactionMember): void {
    const faction = this.factions.get(factionId);
    if (faction) {
      faction.members.push(member);
    }
  }

  listFactions(): Faction[] {
    return Array.from(this.factions.values());
  }
}