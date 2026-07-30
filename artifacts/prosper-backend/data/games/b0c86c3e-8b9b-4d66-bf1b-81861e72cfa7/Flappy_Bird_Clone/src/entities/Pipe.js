import { Constants } from '../utils/Constants.js';

export class Pipe {
    constructor(scene, x, y, isTop, gapY) {
        this.scene = scene;
        this.isTop = isTop;
        this.passed = false;
        
        // Create pipe sprite
        const textureKey = isTop ? 'pipe_top' : 'pipe_bottom';
        this.sprite = scene.physics.add.sprite(x, y, textureKey);
        
        // Set size based on actual texture
        this.sprite.setSize(Constants.PIPE_WIDTH, Constants.PIPE_HEIGHT || 100);
        
        // Movement
        this.sprite.setVelocityX(-Constants.PIPE_SPEED);
        
        // Gap positioning
        if (isTop) {
            this.sprite.setY(gapY - Constants.PIPE_GAP / 2);
        } else {
            this.sprite.setY(gapY + Constants.PIPE_GAP / 2);
        }
        
        // Mark as passed when it moves past bird
        this.markPassed = () => {
            this.passed = true;
        };
    }

    update() {
        // Update position
        this.sprite.x += this.sprite.body.velocity.x;
        
        // Update rotation slightly for visual effect
        this.sprite.setRotation(0);
    }

    destroy() {
        this.sprite.destroy();
    }

    getGapY() {
        return this.isTop ? 
            this.sprite.y + Constants.PIPE_GAP / 2 : 
            this.sprite.y - Constants.PIPE_GAP / 2;
    }

    getGapHeight() {
        return Constants.PIPE_GAP;
    }
}