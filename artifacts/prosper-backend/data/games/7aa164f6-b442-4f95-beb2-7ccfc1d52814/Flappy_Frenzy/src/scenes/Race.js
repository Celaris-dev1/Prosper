import Phaser from 'phaser';
import Car from '../entities/Car';
import AIOpponent from '../entities/AIOpponent';
import LapManager from '../managers/LapManager';

class Race extends Phaser.Scene {
    constructor() {
        super('Race');
    }

    create() {
        this.car = new Car(this);
        this.opponent = new AIOpponent(this);
        this.lapManager = new LapManager(this);
        this.add.existing(this.car);
        this.add.existing(this.opponent);
        this.add.existing(this.lapManager);
        this.input.on('pointerdown', () => {
            this.car.flap();
        });
    }

    update(time, delta) {
        this.car.update(time, delta);
        this.opponent.update(time, delta);
        this.lapManager.update(time, delta);
        if (this.car.isGameOver()) {
            this.scene.start('Results');
        }
    }
}

export default Race;