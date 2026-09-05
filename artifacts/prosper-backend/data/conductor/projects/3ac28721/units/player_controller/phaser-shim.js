// phaser-shim.js
const AUTO = 0;

class Scene {
    constructor() {
        this.add = {
            sprite: (x, y, texture) => ({
                x,
                y,
                texture,
                setVelocity: () => {},
                setCollideWorldBounds: () => {},
                setDepth: () => {}
            })
        };
        this.input = {
            keyboard: {
                createCursorKeys: () => ({
                    left: { isDown: false },
                    right: { isDown: false },
                    up: { isDown: false },
                    down: { isDown: false }
                })
            }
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
}

class Game {
    constructor(config) {
        this.config = config;
    }
}

export default { AUTO, Scene, Game };