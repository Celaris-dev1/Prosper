export default class PlayerController {
    constructor(scene, sprite, config = {}) {
        this.scene = scene;
        this.sprite = sprite;
        this.speed = config.speed || 200;
        this.keys = scene.input.keyboard.addKeys('W,A,S,D,UP,LEFT,DOWN,RIGHT');
        this.state = 'idle';
        this.direction = 'down';
        this.cameraFollow = config.cameraFollow !== undefined ? config.cameraFollow : true;
        if (this.cameraFollow) {
            scene.cameras.main.startFollow(sprite);
        }
        this.setAnimation('idle');
    }

    update(time, delta) {
        this.handleInput();
        this.updateAnimation();
    }

    handleInput() {
        const { keys, sprite, speed } = this;
        let velocityX = 0;
        let velocityY = 0;
        if (keys.A.isDown || keys.LEFT.isDown) {
            velocityX = -speed;
        } else if (keys.D.isDown || keys.RIGHT.isDown) {
            velocityX = speed;
        }
        if (keys.W.isDown || keys.UP.isDown) {
            velocityY = -speed;
        } else if (keys.S.isDown || keys.DOWN.isDown) {
            velocityY = speed;
        }
        if (velocityX !== 0 && velocityY !== 0) {
            const factor = Math.SQRT1_2;
            velocityX *= factor;
            velocityY *= factor;
        }
        sprite.setVelocity(velocityX, velocityY);
        if (Math.abs(velocityX) > Math.abs(velocityY)) {
            this.direction = velocityX > 0 ? 'right' : 'left';
        } else if (Math.abs(velocityY) > 0) {
            this.direction = velocityY > 0 ? 'down' : 'up';
        }
        if (this.direction === 'left') {
            sprite.setFlipX(true);
        } else if (this.direction === 'right') {
            sprite.setFlipX(false);
        }
        this.state = (velocityX !== 0 || velocityY !== 0) ? 'moving' : 'idle';
    }

    updateAnimation() {
        const animKey = this.state === 'moving' ? 'player-walk' : 'player-idle';
        if (this.sprite.anims.currentAnim?.key !== animKey) {
            this.sprite.anims.play(animKey, true);
        }
    }

    setAnimation(state) {
        const animKey = state === 'moving' ? 'player-walk' : 'player-idle';
        this.sprite.anims.play(animKey);
    }
}