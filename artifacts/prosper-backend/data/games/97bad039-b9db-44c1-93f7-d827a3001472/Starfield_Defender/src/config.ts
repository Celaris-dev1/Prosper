export const config = {
  type: Phaser.AUTO,
  parent: 'game',
  width: 800,
  height: 600,
  scene: {
    preload: 'Preload',
    create: 'Menu',
    update: 'Game'
  },
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 0 },
      debug: false
    }
  },
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  input: {
    keyboard: true,
    mouse: true,
    touch: true
  },
  palette: {
    primary: '#3498db',
    secondary: '#e74c3c',
    background: '#1a1d23',
    surface: '#2c3e50',
    text: '#ecf0f1',
    text_muted: '#95a5a6',
    danger: '#c0392b',
    success: '#2ecc71',
    hud_bg: '#00000088',
    hud_text: '#ffffff'
  },
  hud_layout: {
    top_left: 'lives_display',
    top_right: 'score',
    top_center: 'wave_number',
    bottom_center: 'empty',
    bottom_right: 'empty',
    font_size_hud: 20,
    font_size_title: 48
  }
};