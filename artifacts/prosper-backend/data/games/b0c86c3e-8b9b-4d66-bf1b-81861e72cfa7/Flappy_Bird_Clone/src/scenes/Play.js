import { Constants } from '../utils/Constants.js';
import { Bird } from '../entities/Bird.js';
import { Pipe } from '../entities/Pipe.js';
import { ScoreManager } from '../managers/ScoreManager.js';

export class Play extends Phaser.Scene {
    constructor() {
        super({ key: 'Play' });
    }

    preload() {}

    create() {
        // Background
        this.add.image(Constants.GAME_WIDTH / 2, Constants.GAME_HEIGHT / 2, 'background');
        
        // Ground
        this.ground = this.physics.add.staticGroup();
        const ground = this.physics.add.sprite(
            Constants.GAME_WIDTH / 2, 
            Constants.GAME_HEIGHT - Constants.GROUND_HEIGHT / 2, 
            'ground'
        );
        this.ground.add(ground);
        
        // Bird
        this.bird = new Bird(this, 100, Constants.GAME_HEIGHT / 2);
        
        // Pipes group
        this.pipes = this.physics.add.group();
        
        // Pipe spawner
        this.pipeSpawnTimer = 0;
        this.lastPipeX = Constants.GAME_WIDTH;
        
        // Input handling
        this.input.on('pointerdown', () => {
            if (!this.gameOver && !this.paused) {
                this.bird.flap();
            }
        });
        
        this.input.keyboard.on('keydown-SPACE', () => {
            if (!this.gameOver && !this.paused) {
                this.bird.flap();
            }
        });
        
        // Collision detection
        this.physics.add.overlap(this.bird.sprite, this.pipes, this.handleCollision, null, this);
        this.physics.add.collider(this.bird.sprite, this.ground, this.handleCollision, null, this);
        
        // Score manager
        this.scoreManager = new ScoreManager();
        this.scoreManager.onScoreChanged((score) => {
            this.events.emit('score-changed', score);
        });
        
        this.gameOver = false;
    }

    update(time, delta) {
        if (this.gameOver) return;
        
        // Update bird physics
        this.bird.update();
        
        // Spawn pipes
        this.pipeSpawnTimer += delta;
        if (this.pipeSpawnTimer > Constants.PIPE_SPAWN_RATE) {
            this.spawnPipe();
            this.pipeSpawnTimer = 0;
        }
        
        // Update pipes
        this.pipes.children.iterate((pipe) => {
            if (pipe) {
                pipe.update();
                
                // Check if passed bird
                if (!pipe.passed && pipe.sprite.x < this.bird.sprite.x) {
                    pipe.passed = true;
                    this.scoreManager.incrementScore();
                }
                
                // Remove off-screen pipes
                if (pipe.sprite.x < -Constants.PIPE_WIDTH) {
                    pipe.destroy();
                }
            }
        });
        
        // Check bounds
        if (this.bird.sprite.y > Constants.GAME_HEIGHT || this.bird.sprite.y < 0) {
            this.handleCollision();
        }
    }

    spawnPipe() {
        const gapY = Phaser.Math.Between(
            Constants.PIPE_MIN_HEIGHT + Constants.PIPE_GAP / 2,
            Constants.GAME_HEIGHT - Constants.GROUND_HEIGHT - Constants.PIPE_MAX_HEIGHT - Constants.PIPE_GAP / 2
        );
        
        const topPipe = new Pipe(this, Constants.GAME_WIDTH, gapY, true, gapY);
        const bottomPipe = new Pipe(this, Constants.GAME_WIDTH, gapY, false, gapY);
        
        this.pipes.add(topPipe.sprite);
        this.pipes.add(bottomPipe.sprite);
    }

    handleCollision() {
        if (this.gameOver) return;
        
        this.gameOver = true;
        this.bird.die();
        
        this.scoreManager.saveHighScore();
        this.events.emit('game-over');
        
        setTimeout(() => {
            this.scene.start('GameOver');
        }, 1000);
    }
}