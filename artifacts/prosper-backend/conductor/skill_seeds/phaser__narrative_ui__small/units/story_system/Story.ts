// Branching story engine: nodes, choices with stat effects and requirements, endings and a score. Pure (no Phaser) so a bot can play it headless.
export type Stat = 'trust' | 'nerve' | 'clues';
export const STATS: Stat[] = ['trust', 'nerve', 'clues'];
export type Fx = Partial<Record<Stat, number>>;
export interface Choice { text: string; to: string; fx?: Fx; req?: Fx }
export interface Ending { title: string; verdict: string; bonus: number; tier: 'gold' | 'silver' | 'bronze' | 'bad' }
export interface Node { id: string; bg: 'dusk' | 'night' | 'cellar' | 'dawn' | 'cliff'; speaker?: string; tile?: number; portrait?: string; text: string; fx?: Fx; choices?: Choice[]; ending?: Ending }

const N = (n: Node) => n;
export const NODES: Record<string, Node> = Object.fromEntries([
  N({ id: 'start', bg: 'dusk', text: 'The ferry leaves you on the rocks below Gull Point lighthouse. The light is dark, and the keeper, Old Hale, has not answered a single telegram this week.', choices: [
    { text: 'Knock on the lighthouse door', to: 'door' },
    { text: 'Walk around the tower first', to: 'outside' },
    { text: 'Wait for the tide and the dawn', to: 'wait' }] }),
  N({ id: 'outside', bg: 'dusk', text: 'Boot prints run from the door to the cliff path. The great lens is cracked, and from the outside, not the inside. Someone wanted the light out, and you are angry on Hale\'s behalf.', fx: { clues: 1, nerve: 1 }, choices: [
    { text: 'Follow the prints to the cliff', to: 'cliff' },
    { text: 'Go back and knock', to: 'door' }] }),
  N({ id: 'wait', bg: 'night', text: 'Somewhere above you something sings, thin and cold. Your lantern gutters.', fx: { nerve: -1 }, choices: [
    { text: 'Climb toward the singing', to: 'ghost', req: { nerve: 3 } },
    { text: 'That is enough. Knock on the door', to: 'door' }] }),
  N({ id: 'door', bg: 'dusk', speaker: 'Mara', tile: 99, portrait: 'mara', text: '"You are the inspector. I am Mara, the keeper\'s niece. Come in before the fog does." She does not quite look at you.', choices: [
    { text: 'Ask where Hale is', to: 'mara', fx: { trust: 1 } },
    { text: 'Demand to search the house', to: 'search', fx: { trust: -1, nerve: 1 } },
    { text: 'Ask about the singing', to: 'ghost' }] }),
  N({ id: 'mara', bg: 'night', speaker: 'Mara', tile: 99, portrait: 'mara', text: '"He left at midnight with a trunk and a lantern. He said he would be back for the morning shift. He was not."', choices: [
    { text: 'Ask about the trunk', to: 'trunk', fx: { clues: 1 } },
    { text: 'Ask about the singing', to: 'ghost' },
    { text: 'Thank her and ask for a bed', to: 'night' }] }),
  N({ id: 'trunk', bg: 'night', speaker: 'Mara', tile: 99, portrait: 'mara', text: '"It was heavy. It clanked." Her hands shake. "Hale never carried anything he could not lift, and he could not lift that."', choices: [
    { text: 'Press her: she is hiding something', to: 'confront' },
    { text: 'Let it go for now', to: 'night', fx: { trust: 1 } }] }),
  N({ id: 'confront', bg: 'night', speaker: 'Mara', tile: 99, portrait: 'mara', text: 'She breaks. "They paid him to flash the light at the wrong times. Smugglers. When he wanted out, they took him. I have kept the key to the cellar ever since."', fx: { clues: 1 }, choices: [
    { text: 'Believe her and take the key', to: 'cellar', fx: { trust: 2 } },
    { text: 'Arrest her for aiding smugglers', to: 'end_cold', fx: { trust: -3 } }] }),
  N({ id: 'search', bg: 'night', text: 'A cellar hatch, chained shut. The chain is new.', choices: [
    { text: 'Pick the lock', to: 'cellar', req: { nerve: 3 }, fx: { nerve: -1 } },
    { text: 'Ask Mara for the key', to: 'cellar', req: { trust: 3 } },
    { text: 'Give up for tonight', to: 'night' }] }),
  N({ id: 'ghost', bg: 'night', speaker: 'The Singer', tile: 121, portrait: 'singer', text: '"I sang to ships for forty years," the pale keeper says. "Hale is not dead. They are keeping him where the sea is loud. Bring the lamp back and I will rest."', fx: { clues: 1, nerve: -1 }, choices: [
    { text: 'Promise to bring the lamp back', to: 'night', fx: { trust: 1 } },
    { text: 'Tell it that ghosts are not evidence', to: 'night', fx: { nerve: 1 } }] }),
  N({ id: 'cliff', bg: 'cliff', text: 'A signal fire pit, a boat landing, and a coil of rope still wet. Someone was here an hour ago. The wind at the edge makes you feel very awake.', fx: { clues: 1, nerve: 1 }, choices: [
    { text: 'Hide and watch the landing', to: 'stranger' },
    { text: 'Go back to the lighthouse', to: 'door' }] }),
  N({ id: 'stranger', bg: 'cliff', speaker: 'The Stranger', tile: 111, portrait: 'stranger', text: 'A man in a long coat lights the pit and flashes the sea three times. A boat answers. He does not know you are there.', choices: [
    { text: 'Arrest him on the spot', to: 'end_bold', req: { nerve: 4 } },
    { text: 'Bluff: you are the new buyer', to: 'cellar', req: { clues: 3 }, fx: { nerve: 1 } },
    { text: 'Slip away and tell no one', to: 'night' }] }),
  N({ id: 'cellar', bg: 'cellar', speaker: 'Hale', tile: 97, portrait: 'hale', text: 'In the cellar, tied to a barrel but alive, is Old Hale. "The ledger," he says. "They keep a ledger. Take it, or take me. You cannot carry both up the stairs."', fx: { clues: 1 }, choices: [
    { text: 'Carry out Hale', to: 'dawn', fx: { trust: 2 } },
    { text: 'Carry out the ledger', to: 'ledger' }] }),
  N({ id: 'ledger', bg: 'cellar', text: 'Names, dates, boat numbers: every run for three years, in a clerk\'s neat hand. One name appears on every page.', fx: { clues: 2 }, choices: [
    { text: 'Go back down for Hale as well', to: 'dawn', fx: { nerve: -1, trust: 1 } }] }),
  N({ id: 'night', bg: 'night', text: 'You lie awake while the wind tries the shutters. Whatever happened here is still a night away from being a story you can tell.', choices: [
    { text: 'Light the lamp and call the coast guard', to: 'dawn', req: { clues: 2 } },
    { text: 'Sleep and decide in the morning', to: 'dawn' }] }),
  N({ id: 'dawn', bg: 'dawn', text: 'Dawn over Gull Point. The sea is flat and gold, and the report in your bag is still blank.', choices: [
    { text: 'Name the smuggling ring and clear Mara', to: 'end_truth', req: { clues: 5, trust: 3 } },
    { text: 'Name the ring: the case is solved', to: 'end_solved', req: { clues: 4 } },
    { text: 'Blame the niece and close the file', to: 'end_wrong' },
    { text: 'Report the keeper missing, case open', to: 'end_open' }] }),
  N({ id: 'end_truth', bg: 'dawn', text: 'Hale is home, Mara is cleared, the ring is in irons and the Singer is quiet. Your report is the only one anyone at head office ever calls perfect.', ending: { title: 'THE LIGHT RETURNS', verdict: 'Everyone who could be saved was saved.', bonus: 60, tier: 'gold' } }),
  N({ id: 'end_solved', bg: 'dawn', text: 'The ring is broken and the case closed. But no one at Gull Point will look you in the eye, and the lighthouse stays dark a long time.', ending: { title: 'CASE CLOSED', verdict: 'Right answer, cold victory.', bonus: 35, tier: 'silver' } }),
  N({ id: 'end_bold', bg: 'cliff', text: 'You arrest him at the fire and the boat sheers away into the dark. He talks. By noon the cellar is open, but you never learn what the ledger held.', ending: { title: 'ARRESTED AT THE FIRE', verdict: 'Brave, quick, and half the story.', bonus: 30, tier: 'silver' } }),
  N({ id: 'end_cold', bg: 'night', text: 'You walk Mara to the ferry in irons. Hale is found three days later by a fisherman, and he never forgives anyone, least of all you.', ending: { title: 'BY THE BOOK', verdict: 'The book was wrong this time.', bonus: 5, tier: 'bad' } }),
  N({ id: 'end_wrong', bg: 'dawn', text: 'The niece is tried and the real culprits sail on. The lamp stays dark and the Singer sings for another forty years.', ending: { title: 'WRONG LIGHT', verdict: 'An innocent paid for the guilty.', bonus: 0, tier: 'bad' } }),
  N({ id: 'end_open', bg: 'dawn', text: 'You file the case as open. It stays open. Gull Point flashes at the wrong times for another year, until someone better prepared comes along.', ending: { title: 'OPEN FILE', verdict: 'Nothing proven, no one hurt, nothing solved.', bonus: 12, tier: 'bronze' } }),
].map((n) => [n.id, n]));

export interface StoryOpts { difficulty?: 'easy' | 'normal' | 'hard'; nerve?: number; trust?: number }
const SHIFT = { easy: -1, normal: 0, hard: 1 } as const;
const clamp = (v: number) => Math.max(0, Math.min(10, v));

export class Story {
  stats: Record<Stat, number>;
  nodeId = 'start';
  visited = new Set<string>(['start']);
  path: string[] = ['start'];
  difficulty: 'easy' | 'normal' | 'hard';
  constructor(o: StoryOpts = {}) {
    this.difficulty = o.difficulty ?? 'normal';
    this.stats = { trust: o.trust ?? 2, nerve: o.nerve ?? 3, clues: 0 };
    this.apply(NODES.start.fx);
  }
  get node(): Node { return NODES[this.nodeId]; }
  get ended() { return !!this.node.ending; }
  private apply(fx?: Fx) { if (fx) for (const s of STATS) if (fx[s]) this.stats[s] = clamp(this.stats[s] + fx[s]!); }
  /** The needed value of a stat for a requirement at this difficulty (easy asks one less, hard one more). */
  need(req: Fx, s: Stat) { return Math.max(0, (req[s] ?? 0) + (req[s] ? SHIFT[this.difficulty] : 0)); }
  available(c: Choice) { return !c.req || STATS.every((s) => this.stats[s] >= this.need(c.req!, s)); }
  choices() { return (this.node.choices ?? []).map((c, i) => ({ i, c, ok: this.available(c) })); }
  choose(i: number): boolean {
    const c = this.node.choices?.[i];
    if (!c || !this.available(c)) return false;
    this.apply(c.fx);
    this.nodeId = c.to;
    // a node's own effects count once per run, so walking back and forth cannot farm clues
    if (!this.visited.has(c.to)) { this.visited.add(c.to); this.apply(this.node.fx); }
    this.path.push(c.to);
    return true;
  }
  score() { const e = this.node.ending; return e ? this.stats.clues * 10 + this.stats.trust * 5 + this.stats.nerve * 3 + e.bonus : 0; }
  save() { return { stats: this.stats, node: this.nodeId, visited: [...this.visited], path: this.path, difficulty: this.difficulty }; }
  load(s: ReturnType<Story['save']>) { this.stats = { ...s.stats }; this.nodeId = s.node; this.visited = new Set(s.visited); this.path = [...s.path]; this.difficulty = s.difficulty; }
}
