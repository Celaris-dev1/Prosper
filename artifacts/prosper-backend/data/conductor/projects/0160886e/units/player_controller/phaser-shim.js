// Minimal Phaser shim for environments without the full library.
// Provides just enough to allow the unit to load without errors.
if (typeof Phaser === 'undefined') {
    window.Phaser = {
        AUTO: 0,
        Scene: class {
            constructor(key) { this.key = key; this.scene = { start: () => {}, launch: () => {} }; this.events = { emit: () => {} }; }
            add = { text: () => {}, sprite: () => {} };
            physics = { add: { existing: () => {} } };
            input = { keyboard: { createCursorKeys: () => ({ left: { isDown: false }, right: { isDown: false }, up: { isDown: false }, down: { isDown: false } }) } };
        },
        Game: class {
            constructor(config) { window.gameConfig = config; }
        },
        Types: {
            Core: { GameConfig: {} }
        }
    };
}