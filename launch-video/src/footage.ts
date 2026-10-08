// Footage slots shown in the 30-42s section, in order.
// A slot plays public/footage/clipN.mp4 (N = slot number, 1-based) when that
// file exists. Otherwise a dark placeholder with the title below is shown.
export const footageTitles: string[] = [
  'Neon Racer 3D',
  'Mossy Ruins Dash',
  'Dungeon Crawl',
  'Star Shooter',
  'Sky Lane Circuit',
  'Orbital Trader',
  'Cozy City',
  'Zombie Arena',
];

export const footageSlotFrames = 44; // 3 beats at 123 BPM

// Tag alternates 3D / 2D by slot index (slot 1 = 3D).
export const footageTag = (index: number): '2D' | '3D' => (index % 2 === 0 ? '3D' : '2D');

export const footageFile = (slotNumber: number) => `footage/clip${slotNumber}.mp4`;
