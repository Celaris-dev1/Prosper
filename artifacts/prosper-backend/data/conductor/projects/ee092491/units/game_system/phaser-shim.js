// Minimal Phaser shim for browser environments without the real Phaser library.
// This provides just enough API surface for the game system to run in a test harness.
window.Phaser = {
    Game: class {
        constructor(config) {
            this.config = config;
            this.scene = {};
            if (config.scene) {
                const scenes = Array.isArray(config.scene) ? config.scene : [config.scene];
                scenes.forEach(scene => {
                    const key = scene.key || 'default';
                    this.scene[key] = new scene(this);
                });
            }
        }
        start(key) {
            if (this.scene[key]) {
                this.scene[key].create();
            }
        }
    },
    Scene: class {
        constructor() {
            this.add = {
                image: () => {},
                text: () => {},
                sprite: () => {}
            };
            this.physics = {
                add: {
                    existing: () => {}
                }
            };
            this.cameras = {
                main: {
                    setBackgroundColor: () => {}
                }
            };
        }
        create() {}
        update() {}
    },
    AUTO: 0,
    Scale: {
        FIT: 0,
        CENTER_BOTH: 0
    }
};