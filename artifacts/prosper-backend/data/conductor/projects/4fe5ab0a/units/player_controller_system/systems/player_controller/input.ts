import Phaser from 'phaser';

/**
 * Reads horizontal input from the cursor keys.
 * Returns -1 for left, 1 for right, 0 for no input.
 * Ignores undefined keys and treats any unexpected state as 0.
 */
export function getHorizontalInput(
  cursors: Phaser.Types.Input.Keyboard.CursorKeys
): number {
  if (!cursors) {
    return 0;
  }

  const left = cursors.left?.isDown ?? false;
  const right = cursors.right?.isDown ?? false;

  if (left && !right) {
    return -1;
  }
  if (right && !left) {
    return 1;
  }
  return 0;
}