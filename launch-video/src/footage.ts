// Footage slots shown in the 30-42s section, in order.
// A slot plays public/footage/clipN.mp4 (N = slot number, 1-based) when that
// file exists. Otherwise a dark placeholder with the title below is shown.
export const footageTitles: string[] = ['Grand Prix', 'Meadow Run', 'Neon Arena'];

// A still shown with a slow push-in when no clipN.mp4 exists for the slot.
export const footageStills: string[] = [
  'footage/stills/neon-racer-3d.jpg',
  'footage/stills/meadow-platformer-3d.jpg',
  'footage/stills/neon-arena-3d.jpg',
];

// 2D / 3D per slot, matching the clips above.
export const footageKinds: ('2D' | '3D')[] = ['3D', '3D', '3D'];

export const footageSlotLens = [90, 137, 138]; // frames per slot; the three fill the 12 s scene (365 frames)
export const footageSlotStarts = footageSlotLens.map((_, i) => footageSlotLens.slice(0, i).reduce((a, b) => a + b, 0));

// Tag alternates 3D / 2D by slot index (slot 1 = 3D).
export const footageTag = (index: number): '2D' | '3D' => footageKinds[index] ?? '2D';

export const footageFile = (slotNumber: number) => `footage/clip${slotNumber}.mp4`;
