import { Constants } from '../utils/Constants.js';

export class Preload extends Phaser.Scene {
    constructor() {
        super({ key: 'Preload' });
    }

    preload() {
        // Create procedural assets since we don't have external sprites
        this.createBirdSprite();
        this.createPipeSprites();
        this.createBackground();
        this.createGround();
        this.createUIElements();
    }

    createBirdSprite() {
        const graphics = this.make.graphics({ x: 0, y: 0, add: false });
        
        // Bird body
        graphics.fillStyle(Constants.PALETTE.primary);
        graphics.fillRoundedRect(0, 0, Constants.BIRD_SIZE, Constants.BIRD_SIZE, 8);
        
        // Bird eye
        graphics.fillStyle(Constants.PALETTE.surface);
        graphics.fillCircle(Constants.BIRD_SIZE - 10, 10, 6);
        
        // Bird pupil
        graphics.fillStyle(Constants.PALETTE.text);
        graphics.fillCircle(Constants.BIRD_SIZE - 8, 10, 3);
        
        // Bird beak
        graphics.fillStyle('#FF6B35');
        graphics.fillTriangle(Constants.BIRD_SIZE, 15, Constants.BIRD_SIZE + 10, 20, Constants.BIRD_SIZE, 25);
        
        graphics.generateTexture('bird', Constants.BIRD_SIZE, Constants.BIRD_SIZE);
        graphics.clear();
    }

    createPipeSprites() {
        const pipeGraphics = this.make.graphics({ x: 0, y: 0, add: false });
        
        // Top pipe
        pipeGraphics.fillStyle(Constants.PALETTE.secondary);
        pipeGraphics.fillRect(0, 0, Constants.PIPE_WIDTH, 100);
        pipeGraphics.lineStyle(3, '#059669');
        pipeGraphics.strokeRect(0, 0, Constants.PIPE_WIDTH, 100);
        pipeGraphics.generateTexture('pipe_top', Constants.PIPE_WIDTH, 100);
        
        // Bottom pipe
        pipeGraphics.fillStyle(Constants.PALETTE.secondary);
        pipeGraphics.fillRect(0, 0, Constants.PIPE_WIDTH, 100);
        pipeGraphics.lineStyle(3, '#059669');
        pipeGraphics.strokeRect(0, 0, Constants.PIPE_WIDTH, 100);
        pipeGraphics.generateTexture('pipe_bottom', Constants.PIPE_WIDTH, 100);
        
        pipeGraphics.clear();
    }

    createBackground() {
        const bgGraphics = this.make.graphics({ x: 0, y: 0, add: false });
        bgGraphics.fillStyle(Constants.PALETTE.background);
        bgGraphics.fillRect(0, 0, Constants.GAME_WIDTH, Constants.GAME_HEIGHT);
        bgGraphics.generateTexture('background', Constants.GAME_WIDTH, Constants.GAME_HEIGHT);
        bgGraphics.clear();
    }

    createGround() {
        const groundGraphics = this.make.graphics({ x: 0, y: 0, add: false });
        groundGraphics.fillStyle(Constants.PALETTE.success);
        groundGraphics.fillRect(0, 0, Constants.GAME_WIDTH, Constants.GROUND_HEIGHT);
        groundGraphics.generateTexture('ground', Constants.GAME_WIDTH, Constants.GROUND_HEIGHT);
        groundGraphics.clear();
    }

    createUIElements() {
        // UI textures created on demand in UI scene
    }

    create() {
        this.scene.start('Menu');
    }
}