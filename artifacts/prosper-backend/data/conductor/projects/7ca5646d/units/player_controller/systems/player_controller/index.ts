import { MovementLogic } from './movement_logic.js';
import { InputHandler } from './input_handler.js';

export class PlayerController {
    private scene: Phaser.Scene;
    private movementLogic: MovementLogic;
    private inputHandler: InputHandler;

    constructor(scene: Phaser.Scene) {
        this.scene = scene;
        this.movementLogic = new MovementLogic();
        this.inputHandler = new InputHandler(scene);
        
        this.inputHandler.on('jump', () => this.jump());
        this.inputHandler.on('run', (direction) => this.run(direction));
    }

    private jump() {
        if (this.movementLogic.canJump()) {
            this.movementLogic.jump();
        }
    }

    private run(direction: number) {
        this.movementLogic.run(direction);
    }

    update(time: number, delta: number) {
        this.movementLogic.update(time, delta);
    }
}