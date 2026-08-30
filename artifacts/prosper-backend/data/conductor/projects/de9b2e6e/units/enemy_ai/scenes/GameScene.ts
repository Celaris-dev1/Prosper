import Phaser from 'phaser';
import EnemyAI from '../EnemyAI';

export default class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  create() {
    const enemy = new EnemyAI(this);
    // TO DO: Implement enemy AI integration with scene
    console.log('Game Scene Created. Enemy AI Instance:', enemy);
  }
}