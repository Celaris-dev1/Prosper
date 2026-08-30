import { Movement } from './movement.js';
import { InputHandler } from './input_handler.js';

export class PlayerController {
    private scene: Phaser.Scene;
    private movement: Movement;
    private inputHandler: InputHandler;

    constructor(scene: Phaser.Scene) {
        this.scene = scene;
        this.movement = new Movement(scene);
        this.inputHandler = new InputHandler(scene);

        this.inputHandler.on('dash', () => this.movement.dash());
        this.inputHandler.on('jump', () => this.movement.jump());
    }

    update(time: number, delta: number) {
        this.movement.update(time, delta);
        this.inputHandler.update(time, delta);
    }
}