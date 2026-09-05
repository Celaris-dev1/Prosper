import { createFaction, getFaction, addMember, listFactions } from './faction_system';
import { Faction } from './faction_system/models';

describe('Faction System', () => {
  test('create and retrieve faction', () => {
    const faction = createFaction('f1', 'Rebels', 'Fighters');
    expect(faction.id).toBe('f1');
    expect(getFaction('f1')).toEqual(faction);
  });

  test('add member to faction', () => {
    addMember('f1', { id: 'm1', name: 'Luke', role: 'Leader' });
    const faction = getFaction('f1');
    expect(faction?.members).toHaveLength(1);
  });

  test('list factions', () => {
    expect(listFactions().length).toBeGreaterThan(0);
  });
});