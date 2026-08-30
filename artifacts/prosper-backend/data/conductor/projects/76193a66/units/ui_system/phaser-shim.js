// Minimal Phaser shim for UI system
const Phaser = {
    AUTO: 0,
    CANVAS: 1,
    WEBGL: 2,
    Scene: class {
        constructor(key) {
            this.key = key;
            this.add = {
                text: (x, y, text, style) => {
                    console.log(`Text added at (${x}, ${y}): ${text}`);
                    return { setOrigin: () => {} };
                }
            };
        }
    },
    Game: class {
        constructor(config) {
            console.log('Game initialized with config:', config);
            if (config.scene) {
                config.scene.forEach(scene => {
                    if (typeof scene === 'function') {
                        new scene();
                    } else if (typeof scene === 'object' && scene.create) {
                        scene.create();
                    }
                });
            }
        }
    }
};
window.Phaser = Phaser;