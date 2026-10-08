// Footage slots shown in the 30-42s section, in order.
// A slot plays public/footage/clipN.mp4 (N = slot number, 1-based) when that
// file exists. Otherwise a dark placeholder with the title below is shown.
export const footageTitles: string[] = [
  'Rally Top-Down Racer',
  'Canyon Dust Rally',
  'Penguin Auto-Battler Runner',
  'Neon Harbor Time Trial',
  'Clockwork Tower Climb',
];

// 2D / 3D per slot, matching the clips above.
export const footageKinds: ('2D' | '3D')[] = ['2D', '3D', '2D', '3D', '3D'];

export const footageSlotFrames = 70; // 4 beats at 103.4 BPM

// Tag alternates 3D / 2D by slot index (slot 1 = 3D).
export const footageTag = (index: number): '2D' | '3D' => footageKinds[index] ?? '2D';

export const footageFile = (slotNumber: number) => `footage/clip${slotNumber}.mp4`;
