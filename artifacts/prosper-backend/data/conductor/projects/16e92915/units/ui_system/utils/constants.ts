/**
 * Defines global constants for the game, such as dimensions, colors, and font styles.
 * This centralizes configuration for easy modification and consistency across the UI.
 */

// Game Dimensions
export const GAME_WIDTH = 800;
export const GAME_HEIGHT = 600;

// Colors (Hexadecimal)
export const COLOR_PRIMARY = 0x2c3e50; // Dark Blue/Grey
export const COLOR_SECONDARY = 0xecf0f1; // Light Grey
export const COLOR_ACCENT = 0xe74c3c; // Red
export const COLOR_SUCCESS = 0x2ecc71; // Green
export const COLOR_WARNING = 0xf1c40f; // Yellow
export const COLOR_INFO = 0x3498db; // Blue

// Font Styles
export const FONT_FAMILY = 'Press Start 2P'; // A common retro arcade font
export const FONT_SIZE_HEADER = 32;
export const FONT_SIZE_SUBHEADER = 24;
export const FONT_SIZE_BODY = 16;
export const FONT_SIZE_SMALL = 12;

// UI Element Padding/Spacing
export const PADDING_LARGE = 30;
export const PADDING_MEDIUM = 20;
export const PADDING_SMALL = 10;

// Z-index for UI layers (conceptual, Phaser uses depth)
export const DEPTH_BACKGROUND = 0;
export const DEPTH_GAME_ELEMENTS = 10;
export const DEPTH_HUD = 100;
export const DEPTH_MENU = 200;
export const DEPTH_OVERLAY = 300;
export const DEPTH_MODAL = 400;