import Phaser from 'phaser';

class LapManager {
    constructor(scene) {
        this.scene = scene;
        this.lapCount = 0;
        this.checkpoint = 0;
        this.checkpoints = [100, 300, 500, 700];
    }

    update(time, delta) {
        if (this.scene.car.body.x > this.checkpoints[this.checkpoint]) {
            this.checkpoint++;
            this.lapCount++;
            if (this.checkpoint >= this.checkpoints.length) {
                this.checkpoint = 0;
            }
        }
    }
}

export default LapManager;